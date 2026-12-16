# Guía de Estilo, Reglas de Diseño y Generación de Vectores (CircuitPlanner)

Este documento concentra todas las reglas eléctricas, mecánicas y visuales definidas en el proyecto para que cualquier circuito nuevo sea **modular, validable y 100% consistente** antes de soldar.

---

## 1. Arquitectura Estándar de Placa (2×8 cm — 6×28 islas + 4 pads de borde)

Todos los prototipos se diseñan sobre la misma perfboard verde de **2×8 cm** (`6 filas A–F` × `28 columnas 1–28`, paso `2,54 mm`, con `4 pads` grandes en cada extremo y `4` orificios de montaje):

- **Flujo de señal estricto de Izquierda → Derecha:**
  `Entrada (MIC / BAT)` → `Conmutación / Preamp (DPDT / Op-Amp)` → `Controles (VOL / TONO)` → `Salida (JACK / OUT)`.
- **Rieles horizontales fijos (parte inferior):**
  - **`Fila F` (Cols `1–28`):** **RIEL `GND` (Negro)** continuo de punta a punta.
  - **`Fila E` (Cols `1–26` en activos):** **RIEL `+9V` (Rojo)** continuo. En circuitos pasivos queda libre.
- **Extremos verticales dedicados:**
  - **Extremo Izquierdo (`Col 1`, vertical):** Reservado para **`BAT 9V` (2P: `-9V`, `+9V`)** en circuitos activos.
  - **Extremo Derecho (`Col 28`, vertical):** Reservado para **`JACK` (3P en pasivos / 4P TRS en activos)** o **`OUT` (3P estilo EMG)** en módulos standalone.
- **Línea Superior (`Fila A`):** Borneras de `MIC` y controles (`DPDT`, `VOL`, `TONO`).
- **Regla de caras al soldar:**
  - **Cara de abajo (reverso):** Rieles continuos (`Fila F` y `Fila E`) con alambre pelado estañado y conexiones cortas.
  - **Cara de arriba (frente):** Componentes, borneras, zócalos y puentes largos aislados si hicieran falta.

---

## 2. Estándar Plug & Play (Borneras, Zócalos y Batería)

1. **Borneras completas obligatorias:**
   - **Potenciómetros:** siempre a bornera de **3 pines** (`V3, V2, V1` o `T3, T2, T1`), incluso cuando un pin no se usa en la placa (se marca como `NC`).
   - **Switch Push-Pull (DPDT):** siempre a bornera de **6 pines** (`A1, C1, A2, B1, C2, B2`).
   - **Micrófono 4-wire + malla:** siempre a bornera de **5 pines** (`V, R, B, N, M`), conservando intacto el código de colores original del fabricante (Musiclily: `Verde`, `Rojo`, `Blanco`, `Negro`, `Gris/Malla`).
2. **Zócalos obligatorios para ICs:**
   - Todo integrado activo se monta en **zócalo DIP-8** (Cols centrales, `Filas A–D`, muesca a la izquierda: pines `1–4` en `Fila D`, pines `5–8` en `Fila A`), dejando libres las filas `E` (`+9V`) y `F` (`GND`).
   - Esto permite intercambiar `TLC071` ↔ `TL071` sin desoldar.
3. **Corte automático de batería (Jack Estéreo TRS):**
   - `BAT +9V` va directo al **Riel `+9V` (`Fila E`)**.
   - `BAT -9V` va **exclusivamente** a `JACK RING` (nunca directo a `GND`). Al enchufar un cable mono de instrumento, el plug puentea `RING` con `SLEEVE (GND)` y enciende el circuito; al desenchufar, desconecta la batería.
4. **BOM detallada obligatoria:**
   - Cada circuito nuevo debe sumar su tabla BOM completa (Categoría, Componente, Valor/Especificación, Cantidad, Notas) en el [`README.md`](./README.md) principal.

---

## 3. Estándar de Cables Cinta Dupont "Rainbow"

Para evitar enredos y errores de orden al conectar/desconectar, se cortan **tiras pegadas de colores consecutivos** de la cinta Dupont estándar de 10 colores (código de resistencias):

`Negro → Marrón → Rojo → Naranja → Amarillo → Verde → Azul → Violeta → Gris → Blanco`

| Bornera | Pines | Tira consecutiva asignada |
| :--- | :---: | :--- |
| **`MIC`** | 5P | *(Código original Musiclily: Verde, Rojo, Blanco, Negro, Gris)* |
| **`DPDT`** | 6P | `Marrón – Rojo – Naranja – Amarillo – Verde – Azul` |
| **`VOL`** | 3P | `Verde – Azul – Violeta` |
| **`TONO`** | 3P | `Naranja – Amarillo – Verde` |
| **`BAT`** | 2P | `Marrón (-9V) – Rojo (+9V)` |
| **`JACK`** | 3P / 4P | `Azul – Violeta – Gris` (+ `Blanco` en TRS 4P) |

---

## 4. Flujo de Validación Eléctrica (ERC) antes de Dibujar

Nunca se dibuja un plano sin antes validar su netlist `.json`:

1. **Definir `circuito_N.json`** con la grilla `6×28`, borneras, componentes en placa y redes (`net`).
2. **Ejecutar el validador ERC (`validar_circuito_N.py`):**
   - Verifica el estándar de borneras completas.
   - Detecta colisiones físicas en `(col, row)`.
   - Detecta pines flotantes (solo `NC` explícito permitido).
   - Simula estados del Push-Pull (`SERIE`/`PARALELO` o `BYPASS`/`BOOST`) y calcula ganancia teórica en `dB`.
   - Verifica el corte de batería (`BAT -9V == JACK RING` y `!= GND`).
   - Genera automáticamente el grafo lógico **Mermaid (`.mmd`)**.

---

## 5. Estilo Visual para Generación de Vectores (SVG)

Para garantizar precisión eléctrica total (sin errores de trazado ni cables faltantes), los diagramas se generan programáticamente en **SVG vectorial** leyendo directamente del `.json` validado:

1. **Vista Doble Cara para circuitos complejos/activos (`FRENTE` + `REVERSO`):**
   - **1. FRENTE (Cara de Componentes):** muestra solo la placa `6×28`, borneras azules con anillos de color Dupont Rainbow, zócalo DIP-8, trimpots, resistencias y capacitores. **Sin cables encima.**
   - **2. REVERSO (Cara de Soldadura / Wiring):** mismas coordenadas `Col 1→28`, mostrando **solo las semillas/patas** (puntos dorados, grises para `NC`) y **el 100% de las redes cableadas** generadas automáticamente desde `circuito_N.json`.
2. **Cables externos limpios (en diagramas de cableado externo):**
   - Cada cable sale escalonado en `Y` para evitar solapamientos.
   - En switches `DPDT` de 2 columnas × 3 filas, los pines izquierdos (`A1, C1, A2`) salen **hacia la izquierda** y los derechos (`B1, C2, B2`) **hacia la derecha** para no tapar los pines inferiores.
3. **Validación XML obligatoria:**
   - Todo SVG generado debe escapar caracteres especiales (`&amp;`) y pasar validación con `xml.etree.ElementTree.parse()` antes de darse por terminado.
