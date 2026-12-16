# Proyecto: Circuitos Plug & Play para Bajo Eléctrico

Colección modular de circuitos pasivos y activos para bajo armados sobre **placas experimentales de 2×8 cm (6×28 islas + 4 pads de borde)** con borneras a tornillo y puentes de colores, diseñados para experimentar, intercambiar módulos y comparar sonidos sin resoldar micrófonos ni potenciómetros.

> **Documentación de estilo y reglas:** Ver [ESTILO_Y_REGLAS.md](./ESTILO_Y_REGLAS.md) (reglas de placa, borneras, cinta Dupont Rainbow, validación ERC y estilo de generación de vectores SVG).

---

## 1. Estándar del Proyecto

- **Placa base:** Perfboard verde 2×8 cm (`6 filas A–F` × `28 columnas 1–28`, más `4 pads` grandes en cada extremo).
- **Arquitectura estándar de rieles y extremos (flujo izquierda → derecha):**
  - **Fila `F` (toda la línea inferior):** **RIEL `GND` (Negro)** continuo de punta a punta (Cols `1–28`).
  - **Fila `E` (en circuitos activos):** **RIEL `+9V` (Rojo)** continuo. (En pasivos queda libre).
  - **Extremo Izquierdo:** Reservado para **Batería 9V** en circuitos activos.
  - **Extremo Derecho (vertical, Col `28`):** **Bornera del JACK + Puente** (`TIP`, `RING` en activos, `GND`, `PTE`).
  - **Fila `A` (línea superior):** **Borneras de Micrófono y Controles** (`MIC` → `DPDT` → `VOL` → `TONO`).
- **Borneras completas obligatorias (Plug & Play):**
  - **Potenciómetros:** siempre a bornera de **3 pines** (incluso si algún pin queda `NC` / sin conexión en la placa).
  - **Switch Push-Pull (DPDT):** siempre a bornera de **6 pines** (`A1, C1, A2, B1, C2, B2`).
  - **Micrófono 4-wire + malla:** bornera de **5 pines** (`V, R, B, N, M`).
  - **Jack + Masa de puente/carcasas:**
    - Pasivo: **3 pines** (`TIP, GND, PTE`).
    - Activo (con corte de batería): **4 pines** (`TIP, RING, GND, PTE`) usando Jack Estéreo (TRS 1/4").
- **Zócalos obligatorios para ICs:** Todos los circuitos activos usan **zócalo DIP-8** (o el encapsulado que corresponda) para poder intercambiar integrados (ej. `TLC071` ↔ `TL071`) sin desoldar.
- **Estándar de Cables Cinta Dupont "Rainbow" (colores consecutivos):**
  Secuencia estándar de 10 colores de la cinta (código de resistencias):
  `Negro` → `Marrón` → `Rojo` → `Naranja` → `Amarillo` → `Verde` → `Azul` → `Violeta` → `Gris` → `Blanco`
  - **Ventaja Plug & Play:** Se corta una tirita de cables **pegados** por cada componente (sin separarlos), respetando el orden consecutivo:
    - **Pote Volumen (3P):** 3 colores consecutivos (ej. `Verde – Azul – Violeta`).
    - **Pote Tono (3P):** 3 colores consecutivos (ej. `Naranja – Amarillo – Verde`).
    - **Push-Pull DPDT (6P):** 6 colores consecutivos (ej. `Marrón – Rojo – Naranja – Amarillo – Verde – Azul`).
    - **Jack TRS + Puente (4P):** 4 colores consecutivos (ej. `Azul – Violeta – Gris – Blanco` o `Negro – Marrón – Rojo – Naranja`).
    - **Batería 9V (2P):** `Negro` (`-9V`) y `Rojo` (`+9V`) (o `Marrón – Rojo` consecutivos).
- **Código de colores estándar para puentes:**
  - **Verde:** Señal `HOT`
  - **Negro:** Masa común `GND`
  - **Rojo (`+9V`):** Alimentación positiva de batería
  - **Violeta (`4,5V`):** Tierra virtual (`Vref`)
  - **Azul:** Salida al Jack (`TIP`)
  - **Naranja:** Filtro de tono (hacia el capacitor)
  - **Amarillo:** Puentes de conmutación (`SERIE` / `BYPASS`)
  - **Rojo / Blanco (en MIC):** Bobinas `N-Finish` / `S-Finish`
  - **Gris punteado:** Pin `NC` (conectado a bornera por estándar, sin puente en placa)

---

## 2. Flujo de Trabajo (Diseño → Validación → Diagrama)

1. **Definir el Netlist (`circuito_N.json`)** con las borneras, coordenadas `(col, row)` y redes.
2. **Validar eléctricamente (ERC)** con el script validador antes de dibujar o soldar:
   ```bash
   python3 "circuito 1/validar_circuito.py" "circuito 1/circuito_1.json"
   python3 "circuito 2/validar_circuito_2.py" "circuito 2/circuito_2.json"
   ```
3. **Revisar el grafo Mermaid (`.mmd`)** generado automáticamente cuando el ERC pasa en verde.
4. **Armar / generar plano vectorial (`.svg`)** sobre la grilla exacta `6×28`.

---

## 3. Índice de Circuitos

| Circuito | Descripción | Estado | Carpeta |
| :--- | :--- | :---: | :--- |
| **Circuito 1** | Bajo Pasivo: Musiclily 4-wire + Volumen + Tono (47nF) + Push-Pull **Serie / Paralelo** | Validado (ERC OK + SVG) | [`circuito 1/`](./circuito%201/README.md) |
| **Circuito 2** | Bajo Pasivo + Booster **`TLC071`/`TL071`** (+10 a +20 dB con Trimpot 50kΩ) + Push-Pull **True Bypass** + **Corte de batería (Jack TRS)** | Validado (ERC OK + SVG) | [`circuito 2/`](./circuito%202/README.md) |
| **Circuito 3** | **Micro-Preamp Estilo EMG** (0 a +10 dB, Trimpot 10kΩ, ultra-transparente, 10 componentes para meter dentro de la pastilla) | Validado (ERC OK + SVG) | [`circuito 3/`](./circuito%203/README.md) |

---

## 4. BOM Detallada por Circuito

### BOM — Circuito 1 (Pasivo Serie / Paralelo)

| Categoría | Componente | Valor / Especificación | Cant. | Notas |
| :--- | :--- | :--- | :---: | :--- |
| Placa | Placa experimental (perfboard) | 2×8 cm (6×28 islas + 4 pads borde) | 1 | Paso 2,54 mm |
| Micrófono | Humbucker bajo 4-wire + malla | Musiclily MM (Verde/Rojo/Blanco/Negro/Malla) | 1 | 4 conductores + blindaje |
| Controles | Potenciómetro Push-Pull DPDT | 500kΩ Log/Audio (6 pines DPDT) | 1 | Volumen o Tono |
| Controles | Potenciómetro común | 500kΩ Log/Audio (o 250kΩ) | 1 | El otro control |
| Pasivos | Capacitor de tono | `47 nF` (`0.047 µF`, código `473`, poliéster) | 1 | Montado en placa (intercambiable) |
| Conectores | Jack hembra 1/4" (6,35 mm) | Mono (TS) | 1 | `TIP` + `SLEEVE` |
| Conectores | Bornera a tornillo (paso 2,54 mm) | 5 pines (MIC) | 1 | Estándar completo |
| Conectores | Bornera a tornillo (paso 2,54 mm) | 6 pines (o 2×3 pines) (DPDT) | 1 | Estándar completo |
| Conectores | Bornera a tornillo (paso 2,54 mm) | 3 pines (VOL, TONO, JACK+PTE) | 3 | `TONO T3` queda `NC` |
| Cableado | Puentes / cable unifilar de colores | Verde, Negro, Rojo, Blanco, Amarillo, Azul, Naranja | — | Para buses y puentes en placa |

### BOM — Circuito 2 (Booster TLC071 +10 a +20 dB + True Bypass + Corte Batería)

| Categoría | Componente | Valor / Especificación | Cant. | Notas |
| :--- | :--- | :--- | :---: | :--- |
| Placa | Placa experimental (perfboard) | 2×8 cm (6×28 islas + 4 pads borde) | 1 | Paso 2,54 mm |
| Activos | Amplificador Operacional (IC) | `TLC071` (o `TL071`), DIP-8 | 1 | Si tiene pin 8 `SHDN`, unir a `+9V` |
| Activos | **Zócalo para IC** | **DIP-8** (torneado o estándar) | **1** | **Obligatorio** para intercambiar ICs |
| Ajuste | Trimpot (preset) | `50 kΩ` lineal (horizontal o vertical) | 1 | Ajusta boost de +9,9 dB a +22,8 dB |
| Resistencias | Divisor de tensión `Vref (4,5V)` | `100 kΩ` (1/4 W, 1%) | 2 | `R1_VREF`, `R2_VREF` |
| Resistencias | Bias / Impedancia de entrada | `1 MΩ` (1/4 W, 1%) | 1 | `R_BIAS` (evita pérdida de agudos) |
| Resistencias | Ganancia (rama a masa AC) | `4,7 kΩ` (1/4 W, 1%) | 1 | `R_G` |
| Resistencias | Ganancia mínima (+10 dB) | `10 kΩ` (1/4 W, 1%) | 1 | `R_F` (en serie con el trimpot) |
| Resistencias | Pull-down anti-pop salida | `100 kΩ` (1/4 W, 1%) | 1 | `R_PD` (reduce clic al conmutar) |
| Capacitores | Acople de entrada | `100 nF` (`0.1 µF`, código `104`, poliéster) | 1 | `C_IN` |
| Capacitores | Filtrado `Vref`, `C_G` y salida `C_OUT` | `10 µF` / 16V o 25V (electrolítico) | 3 | Respetar polaridad (`+`/`-`) |
| Capacitores | Capacitor de tono | `47 nF` (`0.047 µF`, código `473`, poliéster) | 1 | `C_TONO` |
| Alimentación | Clip de batería 9V + Batería 9V | Alcalina 9V | 1 | `+9V` a placa, `-9V` a `JACK RING` |
| Conectores | Jack hembra 1/4" (6,35 mm) | **Estéreo (TRS)** | 1 | `RING` corta batería al desenchufar |
| Controles | Potenciómetro Push-Pull DPDT | 500kΩ Log/Audio (6 pines DPDT) | 1 | True Bypass (Abajo=Pasivo, Arriba=Boost) |
| Controles | Potenciómetro común | 500kΩ Log/Audio | 1 | Volumen o Tono |
| Micrófono | Humbucker bajo 4-wire + malla | Musiclily MM | 1 | Bobinas en serie (`R`–`B` puenteados) |
| Conectores | Borneras a tornillo (paso 2,54 mm) | 5P (MIC), 6P (DPDT), 3P×2 (VOL/TONO), 2P (BAT), 4P (JACK) | 6 | Total: 23 pines en bornera |

### BOM — Circuito 3 (Micro-Preamp Estilo EMG, 0 a +10 dB, 9V)

| Categoría | Componente | Valor / Especificación | Cant. | Notas |
| :--- | :--- | :--- | :---: | :--- |
| Placa | Placa experimental (prototipo) | 2×8 cm (6×28 islas + 4 pads borde) | 1 | Luego miniaturizable (SMD `SOIC-8`) dentro de la pastilla |
| Activos | Amplificador Operacional (IC) | `TLC071` (o `TL071`), DIP-8 | 1 | Si tiene pin 8 `SHDN`, unir a `+9V` |
| Activos | **Zócalo para IC** | **DIP-8** | **1** | **Obligatorio** en el prototipo para intercambiar ICs |
| Ajuste | Trimpot (preset) | `10 kΩ` lineal | 1 | Ajusta de `0 dB` (buffer puro) a `+9,9 dB` |
| Resistencias | Divisor `Vref (4,5V)` | `100 kΩ` (1/4 W, 1%) | 2 | `R1_VREF`, `R2_VREF` |
| Resistencias | Impedancia de entrada | `1 MΩ` (1/4 W, 1%) | 1 | `R_BIAS` (máxima transparencia) |
| Resistencias | Ganancia (rama a masa AC) | `4,7 kΩ` (1/4 W, 1%) | 1 | `R_G` |
| Resistencias | Pull-down salida | `100 kΩ` (1/4 W, 1%) | 1 | `R_PD` |
| Capacitores | Acople de entrada | `100 nF` (`0.1 µF`, poliéster) | 1 | `C_IN` |
| Capacitores | Filtrado `Vref`, `C_G` y salida `C_OUT` | `10 µF` / 16V o 25V (electrolítico) | 3 | En versión dentro de pastilla usar SMD/tantalio chico |
| Capacitores | Capacitor de tono | `47 nF` (`0.047 µF`, poliéster) | 1 | `C_TONO` (en el bajo, fuera de la pastilla) |
| Alimentación | Clip de batería 9V + Batería 9V | Alcalina 9V | 1 | `+9V` a placa, `-9V` a `JACK RING` |
| Conectores | Jack hembra 1/4" | **Estéreo (TRS)** | 1 | Corte de batería al desenchufar |
| Controles | Potenciómetros Volumen y Tono | `25 kΩ` Log (estilo EMG) o `250k/500k` | 2 | Funciona con ambos por la baja impedancia de salida |
| Conectores | Borneras (prototipo 2×8 cm) | 5P (MIC), 3P×2 (VOL/TONO), 2P (BAT), 4P (JACK) | 5 | Sin Push-Pull (siempre activo) |

---

## 5. Inventario de Electrónica Disponible (Stock)

*Sección reservada para documentar todos los componentes que tenés disponibles en taller (ICs, zócalos, resistencias, capacitores, potenciómetros, borneras, placas, jacks, etc.).*

| Categoría | Componente / Valor | Cantidad disponible | Notas |
| :--- | :--- | :---: | :--- |
| Placas | Perfboard 2×8 cm (6×28 + 4 pads borde) | — | *Completar* |
| ICs / Zócalos | `TLC071` / `TL071` / Zócalo DIP-8 | — | *Completar* |
| Potenciómetros | Push-Pull DPDT / Comunes | — | *Completar* |
| Pasivos | Resistencias / Capacitores / Trimpots | — | *Completar* |
| Conectores | Borneras / Jacks TS y TRS / Clips 9V | — | *Completar* |
| Cableado | Cables Dupont "Rainbow" (cinta 10 colores consecutivos, M-H / H-H) | Disponible | Secuencia: Negro, Marrón, Rojo, Naranja, Amarillo, Verde, Azul, Violeta, Gris, Blanco |
