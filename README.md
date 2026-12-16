# CircuitPlanner Vision

![CircuitPlanner Vision — UI/UX](./app/assets/social_preview.jpg)

**CircuitPlanner Vision** es una aplicación local-first en **Python puro** para diseñar, asistir en tiempo real y verificar el armado y soldadura de **cualquier circuito electrónico** sobre placas experimentales (perfboard `2×8 cm`, `6×28` islas + pads de borde) mediante **webcam o microscopio USB**.

Lo que comenzó como una colección de circuitos modulares para bajo eléctrico evolucionó hacia una **plataforma genérica de creación y armado asistido por visión**, preparada para integrarse con **Skills** que leen, generan y exportan circuitos listos para usar en la aplicación.

---

## Características Principales

- **Interfaz Split-Screen (Dieter Rams / Teenage Engineering):**
  - **Panel Izquierdo (Webcam en vivo):** Stream OpenCV (`1280×720`), calibración automática de placa verde (o manual de 4 esquinas), **Mock AR** de elementos pendientes y **Mockup de componentes** en perspectiva (`MOCKUP COMP`).
  - **Panel Derecho (Vector Interactivo):** SVG `6×28` sincronizado (`FRENTE` ↔ `REVERSO`), resaltado de continuidad por red (click en cualquier pad), tarjeta de paso activo, checklist de armado de perfil bajo a alto y **BOM** agrupado.
- **Detector Multi-Componente en Tiempo Real (`DETECTOR COMP`):**
  - **Resistencias:** Lectura automática del código de colores (IEC 60062, 3/4/5 bandas) y cruce contra el BOM del circuito.
  - **Diodos, Transistores, Capacitores (Film/Cerámicos) y Electrolíticos:** Clasificación visual respaldada por un catálogo de **100 dispositivos comunes** ([`component_catalog.py`](./app/core/component_catalog.py)).
  - **Logger `UNRECOGNIZED`:** Guarda recortes `.png` y metadata `.json` en `app/logs/unrecognized/` cuando aparece un componente no reconocido para futura revisión e integración.
- **QA Temprano & Auto-Avance:**
  - Detección de estabilidad (~1,5 s contra frame base) para avanzar automáticamente de paso, más alertas de cortocircuitos entre redes distintas, pads fuera de paso, desplazamiento `±1` columna y pines sin soldar.

---

## Arquitectura & Skills

La aplicación consume de forma nativa carpetas `circuito */circuito_*.json` y `*_diagrama.svg`.

- **Skills de Creación y Exportación (Próximo paso):** Skills dedicadas que permiten describir o importar un circuito, validar reglas eléctricas (ERC) y exportar automáticamente el paquete `circuito_N.json` + `circuito_N_diagrama.svg` compatible con **CircuitPlanner Vision**.
- **Documentación de estándar y reglas:** Ver [`ESTILO_Y_REGLAS.md`](./ESTILO_Y_REGLAS.md) y [`plan.md`](./plan.md).

```text
circuitplanner/
├── README.md
├── ESTILO_Y_REGLAS.md
├── plan.md
├── circuito 1/ ... circuito N/     # Circuitos (.json, .svg, .mmd, validadores)
└── app/                            # Aplicación CircuitPlanner Vision
    ├── main.py                     # NiceGUI Split-Screen + FastAPI /video_feed
    ├── core/
    │   ├── circuit_model.py        # Parser Pydantic, BOM y planificador de pasos
    │   ├── vision_pipeline.py      # Captura UVC, homografía, Mock AR & Mockup
    │   ├── qa_engine.py            # Auto-avance y detección de fallas QA
    │   ├── component_catalog.py    # Catálogo de 100 dispositivos comunes
    │   ├── component_detector.py   # Detector multi-componente + logger unrecognized
    │   ├── resistor_detector.py    # Decodificador de código de colores
    │   └── component_sprites.py    # Sprites PNG planos para render en vivo
    └── ui/
        ├── theme.py                # Tokens visuales Dieter Rams / TE
        └── svg_view.py             # SVG interactivo 6×28 sincronizado
```

---

## Ejecución Rápida

Requisitos: Python 3.12+, [`uv`](https://docs.astral.sh/uv/) y una webcam/microscopio USB.

```bash
cd app
uv sync
uv run python main.py
```

Abrí `http://127.0.0.1:8080` en tu navegador:
1. Pulsá **`AUTO-DETECTAR`** (o **`CAL 4 ESQ`** para ajuste manual de las 4 esquinas).
2. Pulsá **`BASE VACÍA`** para activar el seguimiento automático y QA.
3. Usá **`MOCK AR`**, **`MOCKUP COMP`** (`C`) y **`DETECTOR COMP`** según necesites.

---

## Circuitos de Referencia Incluidos

- `circuito 1/`: Bajo Pasivo Plug & Play (Serie / Paralelo)
- `circuito 2/`: Bajo Pasivo + Booster `TLC071` (+10 a +20 dB)
- `circuito 3/`: Módulo Micro-Preamp EMG (`TLC071`, 0 a +10 dB)
