# CircuitPlanner Vision — Software Design Document (SDD v0.3)

> **Estado:** Plan aprobado para continuación en otro host.  
> **Repositorio:** `https://github.com/gbenselum/circuitplanner`  
> **Reglas de hardware y vectores:** Ver [`ESTILO_Y_REGLAS.md`](./ESTILO_Y_REGLAS.md) y [`README.md`](./README.md).

---

## 1. Visión General y Principios de Diseño

**Objetivo:** Aplicación de escritorio local-first en **Python puro** para asistir en tiempo real el armado, soldadura e inspección de circuitos de bajo sobre placas experimentales **2×8 cm (6×28 islas + 4 pads de borde)** mediante webcam o microscopio USB.

### Principios Innegociables
1. **Estética Dieter Rams / Teenage Engineering:** Minimalismo funcional extremo. Superficie limpia (gris aluminio / blanco hueso / negro mate), tipografía geométrica + monoespaciada para coordenadas (`A1..F28`), acentos funcionales (naranja técnico para acción activa, verde/amarillo/rojo exclusivamente para estado QA). Cero decoraciones innecesarias.
2. **Sin comandos de voz:** No se incluye reconocimiento ni síntesis de voz. El avance es **automático por detección visual** (con fallback manual por click o atajo de teclado simple).
3. **Mock AR en vivo activable/desactivable:** La vista de webcam debe incluir un toggle simple (`MOCK: ON / OFF`) que superpone en tiempo real sobre el video **únicamente lo que falta colocar o soldar** (componentes, rieles y puentes pendientes), alineado a la grilla `6×28` mediante homografía.
4. **Cero conversión manual de circuitos:** La app consume **nativamente** los archivos `circuito_N.json` y `circuito_N_diagrama.svg` ya generados y validados por ERC en este repositorio.

---

## 2. Reglas de Hardware Integradas (CircuitPlanner Standard)

El motor de planificación y QA conoce y respeta por defecto nuestras reglas de [`ESTILO_Y_REGLAS.md`](./ESTILO_Y_REGLAS.md):

- **Placa base:** Perfboard verde `2×8 cm` — grilla `6 filas (A–F)` × `28 columnas (1–28)`, paso `2,54 mm`, + `4 pads` grandes por extremo.
- **Rieles fijos:**
  - `Fila F` (`Cols 1–28`): **RIEL `GND`** (Negro).
  - `Fila E` (`Cols 1–26` en activos): **RIEL `+9V`** (Rojo).
- **Extremos verticales:** `Col 1` = `BAT 9V` (2P: `-9V`, `+9V`), `Col 28` = `JACK` (3P/4P TRS) o `OUT` (3P EMG).
- **Borneras completas obligatorias:** Potenciómetros siempre `3P` (aunque un pin sea `NC`), `DPDT` siempre `6P`, `MIC` siempre `5P` (código original Musiclily).
- **Zócalo DIP-8 obligatorio:** Todo IC (`TLC071`/`TL071`) se monta sobre zócalo DIP-8 (`Filas A–D`, muesca a la izquierda). El planificador **siempre** indica soldar el zócalo vacío y recién insertar el IC al final.
- **Cinta Dupont "Rainbow":** Tiras consecutivas de 10 colores (`Negro → Marrón → Rojo → Naranja → Amarillo → Verde → Azul → Violeta → Gris → Blanco`) para todas las borneras excepto `MIC`.
- **Corte de batería TRS:** Valida que `BAT -9V` vaya a `JACK RING` y nunca en corto directo a `GND`.

---

## 3. Stack Tecnológico (100% Python, Cero Compilación)

- **UI & Servidor Reactivo:** `NiceGUI` (FastAPI + Vue/Quasar + Tailwind vía Python puro, WebSockets nativos, `ui.run(native=True)` para ventana de escritorio sin navegador).
- **Visión por Computadora:** `opencv-python-headless` + `numpy` (visión clásica determinista a 30–60 FPS en CPU: homografía, muestreo ROI por pad `(col, row)`, detección HSV/LAB de meniscos de estaño y puentes).
- **Validación y Contrato de Datos:** `pydantic` v2 (lee directamente `circuito_N.json`).
- **Gestor de entorno / ejecución:** `uv` (`uv run main.py`).

---

## 4. Contrato de Datos Nativo (Compatibilidad Directa)

La app escanea automáticamente las carpetas `circuito */circuito_*.json` del repositorio. Esquema real ya en uso:

```json
{
  "name": "Circuito 2: ...",
  "board": { "cols": 28, "rows": 6, "edge_pads_per_side": 4 },
  "terminals": [
    {
      "id": "VOL",
      "type": "pot_3pin",
      "row": "A",
      "pins": [
        { "pin": "V3", "col": 20, "desc": "Entrada", "net": "TO_VOL" }
      ]
    }
  ],
  "board_components": [
    {
      "id": "U1",
      "type": "opamp_dip8",
      "value": "TLC071 / TL071",
      "pins": [
        { "pin": "2_IN-", "col": 16, "row": "D", "net": "OP_IN_NEG" }
      ]
    }
  ]
}
```

A partir de este JSON, `core/circuit_model.py` calcula automáticamente:
1. **BOM agrupado** (con cantidad y valores).
2. **Secuencia óptima de armado** (de perfil bajo a perfil alto):
   - Paso 1: Rieles en reverso (`Fila F = GND`, `Fila E = +9V`).
   - Paso 2: Zócalo `DIP-8` (sin el IC colocado) y resistencias.
   - Paso 3: Capacitores de poliéster (`47nF`, `100nF`) y electrolíticos (`10µF`, verificando polaridad `+`/`-`).
   - Paso 4: Trimpot (`10k`/`50k`) y borneras azules (con guía de anillos Dupont Rainbow).
   - Paso 5: Puentes de señal en reverso (verificación red por red).
   - Paso 6: Inserción del IC en el zócalo DIP-8 (muesca a la izquierda) + conexión de cables externos.

---

## 5. Arquitectura del Sistema

```text
+-----------------------------------------------------------------------+
|          NiceGUI Frontend — Estilo Dieter Rams / Teenage Eng.         |
|  [Selector Circuito] [CARA: FRENTE|REVERSO] [MOCK AR: ON|OFF] [CAL]   |
|  +-------------------------------+  +------------------------------+  |
|  |   Panel Izquierdo (Webcam)    |  |   Panel Derecho (Vector)     |  |
|  |  - Stream OpenCV (30-60 FPS)  |  |  - SVG Interactivo (FRENTE / |  |
|  |  - Mock AR en vivo (toggle)   |  |    REVERSO sincronizado)     |  |
|  |    de lo que falta colocar    |  |  - Checklist BOM + Paso Act. |  |
|  |  - Alertas QA (corto/error)   |  |  - Highlight de Red (Net)    |  |
|  +-------------------------------+  +------------------------------+  |
+-----------------------------------+-----------------------------------+
                                    | Estado Reactivo en Memoria
+-----------------------------------v-----------------------------------+
|                      Motor de Orquestación (FSM)                      |
|  +-------------------+  +--------------------+  +------------------+  |
|  |  Planificador     |  |  Tracker de        |  |  Detector de     |  |
|  |  Automático BOM   |  |  Progreso (Diff)   |  |  Fallas (QA)     |  |
|  +-------------------+  +--------------------+  +------------------+  |
+-----------------------------------+-----------------------------------+
                                    | Frames Rectificados (6x28 ROI)
+-----------------------------------v-----------------------------------+
|                   Pipeline OpenCV (Visión Clásica)                    |
|  - Calibración 4 esquinas -> Homografía (col, row) <-> (x, y)         |
|  - Clasificador por pad: VACÍO | COMPONENTE | SOLDADO | PUENTE        |
|  - Renderizador de capa Mock AR (componentes/pistas pendientes)       |
+-----------------------------------------------------------------------+
```

---

## 6. Funcionalidades Clave

### 6.1. Mock AR en Vivo (Toggle Simple)
- Botón/switch dedicado en la barra superior: **`MOCK AR` (`ON` / `OFF`)** (estilo switch físico minimalista).
- Cuando está **`ON`**: proyecta sobre el video rectificado de la webcam una silueta translúcida y limpia **solo de los elementos que aún faltan** (el componente actual resaltado en naranja técnico, los restantes pendientes en gris suave, y en modo `REVERSO` las pistas/rieles que faltan soldar).
- Cuando está **`OFF`**: muestra el video limpio de la webcam (manteniendo solo alertas críticas de cortocircuito si QA está activo).

### 6.2. Modo Espejo / Cara Sincronizada (`FRENTE` ↔ `REVERSO`)
- Un único switch **`FRENTE` / `REVERSO`** sincroniza simultáneamente el SVG interactivo y la matriz de homografía (`Flip X` en el reverso si se da vuelta la placa horizontalmente).
- Indicador visual inequívoco en la barra superior de qué cara está activa.

### 6.3. Seguimiento Automático y QA Temprano (Early QA)
- **Avance automático:** Compara cada celda `(col, row)` contra el frame base de la placa vacía. Al detectar cambio estable (~1,5 s) en los pads del paso actual, lo marca como completado y avanza al siguiente.
- **Detección de fallas:**
  - **Pad equivocado:** Actividad en un pad libre fuera del paso actual → círculo rojo en video y SVG.
  - **Cortocircuito:** Brillo metálico continuo entre dos pads adyacentes de **redes distintas** → alerta crítica (`"Corto detectado entre GND y Pin 3"`).
  - **Pin sin soldar:** Pad requerido sin menisco metálico en modo `REVERSO` → marca amarilla.
  - **Off-by-one:** Componente desplazado 1 agujero respecto a la coordenada esperada.

### 6.4. Simulador de Continuidad Visual (Highlight de Nodos)
- Click en cualquier pad del SVG o de la webcam ilumina toda la red eléctrica conectada (ej. todo el Riel `GND` en Fila `F` o el Riel `+9V` en Fila `E`).

---

## 7. Estructura del Proyecto de Software

```text
circuitplanner/
├── README.md
├── ESTILO_Y_REGLAS.md
├── plan.md                     # Este SDD
├── circuito 1/ ... circuito N/ # Biblioteca de circuitos (.json, .svg, .mmd, validar_*.py)
└── app/                        # Aplicación CircuitPlanner Vision (NiceGUI + OpenCV)
    ├── pyproject.toml          # nicegui, opencv-python-headless, numpy, pydantic
    ├── main.py                 # Entry point + UI Split-Screen (Dieter Rams / TE)
    ├── core/
    │   ├── circuit_model.py    # Parser Pydantic de circuito_N.json + BOM + pasos
    │   ├── vision_pipeline.py  # Captura UVC, homografía 4 puntos, ROI 6x28, Mock AR
    │   └── qa_engine.py        # Diff Netlist vs. estado detectado (cortos/errores)
    └── ui/
        ├── theme.py            # Tokens visuales Dieter Rams / Teenage Engineering
        └── svg_view.py         # Render interactivo de SVG + highlight de nets
```

---

## 8. Roadmap de Implementación (Para Continuar desde Otro Host)

- **Fase 1 — Base & Parser (`app/core/circuit_model.py`):**
  - Inicializar `app/` con `uv init` y dependencias (`nicegui`, `opencv-python-headless`, `numpy`, `pydantic`).
  - Leer `circuito 1`, `circuito 2`, `circuito 3` directamente desde sus `.json` y generar BOM + lista ordenada de pasos.
- **Fase 2 — UI Split-Screen Estilo Dieter Rams / TE (`app/main.py`, `app/ui/`):**
  - Layout limpio: Barra superior (Selector de circuito, `FRENTE|REVERSO`, `MOCK AR: ON|OFF`, `CALIBRAR`), Panel Izquierdo (Webcam), Panel Derecho (SVG + Checklist).
- **Fase 3 — Calibración 4 Puntos + Mock AR en Vivo (`app/core/vision_pipeline.py`):**
  - Click en las 4 esquinas de la placa `2×8 cm` en el video → matriz de homografía → proyección de grilla `6×28` y render del **Mock AR de elementos faltantes** con toggle instantáneo.
- **Fase 4 — Tracker Automático y QA (`app/core/qa_engine.py`):**
  - Captura de frame base (placa vacía), detección de estabilidad (~1,5 s) para avance automático, y detección de cortos / pads erróneos.
