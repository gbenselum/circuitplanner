# Circuito 1: Bajo Pasivo Plug & Play (Volumen + Tono + Serie/Paralelo)

Circuito modular armado sobre **placa experimental de 2×8 cm (6×28 islas + 4 pads de borde)** utilizando **borneras** y **puentes de colores** para poder conectar, desconectar y experimentar sin soldar directamente sobre el micrófono o los potenciómetros.

![Diagrama Circuito 1](./circuito_1_diagrama.svg)

---

## Estándar del proyecto (Plug & Play)

- **Todos los pines de cada potenciómetro (3 pines) y del switch Push-Pull DPDT (6 pines) van siempre conectados a una bornera**, incluso si algún pin no tiene conexión interna en la placa (`NC`).
- Esto te permite cambiar de circuito o reutilizar los potenciómetros y el DPDT en futuros proyectos simplemente desatornillando y moviendo los cables.

---

## 1. Materiales necesarios

- **1× Placa experimental (perfboard) 2×8 cm** (grilla exacta de **6 filas `A–F` × 28 columnas `1–28`** + 4 pads grandes en cada extremo).
- **1× Micrófono Musiclily 4-wire + malla** (humbucker tipo MM).
- **1× Potenciómetro Push-Pull DPDT** (500kΩ Log/Audio — el switch DPDT de 6 pines es independiente del potenciómetro).
- **1× Potenciómetro común** (500kΩ Log/Audio — o 250kΩ si preferís un tono más cálido).
- **1× Capacitor de tono** `47nF` (`0.047µF`, código `473`). *Al ir en la placa, podés cambiarlo fácilmente por 22nF o 33nF para probar.*
- **1× Jack mono 1/4" (6,35 mm)**.
- **Borneras paso 2,54 mm:**
  - `MICRÓFONO`: **5 pines** (Cols `2–6`, Fila `A`)
  - `PUSH-PULL DPDT`: **6 pines** (Cols `9–14`, Fila `A`)
  - `POTE VOLUMEN`: **3 pines** (Cols `18–20`, Fila `A`)
  - `POTE TONO`: **3 pines** (Cols `23–25`, Fila `A`) — *Estándar completo: incluye `T3` como `NC`*
  - `JACK + PUENTE`: **3 pines** (Cols `24–26`, Fila `F`)
- **Puentes/cables de colores:** Verde, Negro, Rojo, Blanco, Amarillo, Azul, Naranja.

---

## 2. Identificación de cables del micrófono (Musiclily)

| Cable | Bobina | Polaridad | Bornera (`Fila A`) | Función |
| :--- | :--- | :---: | :---: | :--- |
| **Verde** | N-Start | `+` | Col `2` (`V`) | Siempre a **Bus HOT (Verde)** |
| **Rojo** | N-Finish | `-` | Col `3` (`R`) | Al común **C1** del Push-Pull |
| **Blanco** | S-Finish | `+` | Col `4` (`B`) | Al común **C2** del Push-Pull |
| **Negro** | S-Start | `-` | Col `5` (`N`) | Siempre a **Bus GND (Negro)** |
| **Malla (Bare)** | Blindaje | `GND` | Col `6` (`M`) | Siempre a **Bus GND (Negro)** |

---

## 3. Mapa exacto de puentes en la placa 6×28

| Color del puente | Fila / Ruta | Desde (Col, Fila) | Hacia (Col, Fila) | Función |
| :--- | :--- | :--- | :--- | :--- |
| **Verde (HOT)** | Bus Fila `B` | `MIC V (2, A)` | `DPDT B2 (14, A)` → `VOL V3 (18, A)` → `TONO T2 (24, A)` | Bus de señal caliente |
| **Negro (GND)** | Bus Fila `E` | `MIC N (5, A)` + `M (6, A)` | `DPDT A2 (11, A)` → `VOL V1 (20, A)` → `Cap 47nF (25, E)` → `JACK GND (25, F)` + `PTE (26, F)` | Bus de masa común |
| **Rojo** | Fila `C` | `MIC R (3, A)` | `DPDT C1 (10, A)` | Retorno bobina Norte |
| **Blanco** | Fila `C` | `MIC B (4, A)` | `DPDT C2 (13, A)` | Inicio bobina Sur |
| **Amarillo** | Fila `D` | `DPDT A1 (9, A)` | `DPDT B1 (12, A)` | Puente de modo **SERIE** |
| **Naranja** | Col `25` | `TONO T1 (25, A)` | `Cap 47nF Pata 1 (25, C)` | Entrada al capacitor de tono |
| **Azul (OUT)** | Fila `D` | `VOL V2 (19, A)` | `JACK TIP (24, F)` | Salida hacia el amplificador |
| *(Sin puente)* | — | `TONO T3 (23, A)` | **NC (Sin conexión)** | Terminal presente por estándar |

---

## 4. Cómo funciona el Push-Pull (Serie / Paralelo)

```text
  [A1] ----(Amarillo)---- [B1]   ← Posición SERIE (perilla abajo)
  [C1] (Rojo)             [C2] (Blanco)  ← Pines centrales (Comunes)
  [A2] (GND)              [B2] (HOT)     ← Posición PARALELO (perilla arriba)
```

- **Modo SERIE (perilla abajo):** `C1` conecta con `A1` y `C2` con `B1`. El puente amarillo une **Rojo con Blanco**. Las dos bobinas quedan en serie (más salida y medios, igual al diagrama de fábrica Musiclily).
- **Modo PARALELO (perilla arriba):** `C1` (Rojo) va a **GND** (`A2`) y `C2` (Blanco) va a **HOT** (`B2`). Las dos bobinas quedan en paralelo con cancelación de ruido (sonido más abierto y brillante).

---

## 5. Validación Eléctrica (ERC) y Diagrama Lógico (Mermaid)

Este circuito está definido en [`circuito_1.json`](./circuito_1.json) y validado automáticamente con [`validar_circuito.py`](./validar_circuito.py):

```bash
python3 "circuito 1/validar_circuito.py" "circuito 1/circuito_1.json"
```

```mermaid
flowchart LR
    subgraph MIC["MIC (pickup_4wire)"]
        MIC_V["V: N-Start (+)"]
        MIC_R["R: N-Finish (-)"]
        MIC_B["B: S-Finish (+)"]
        MIC_N["N: S-Start (-)"]
        MIC_M["M: Malla (Bare)"]
    end
    subgraph DPDT["DPDT (dpdt_6pin)"]
        DPDT_A1["A1: Serie A"]
        DPDT_C1["C1: Común A"]
        DPDT_A2["A2: Paralelo A"]
        DPDT_B1["B1: Serie B"]
        DPDT_C2["C2: Común B"]
        DPDT_B2["B2: Paralelo B"]
    end
    subgraph VOL["VOL (pot_3pin)"]
        VOL_V3["V3: Entrada (CW)"]
        VOL_V2["V2: Cursor (OUT)"]
        VOL_V1["V1: Masa (CCW)"]
    end
    subgraph TONO["TONO (pot_3pin)"]
        TONO_T3["T3: Sin uso (Estándar)"]
        TONO_T2["T2: Cursor"]
        TONO_T1["T1: Al Capacitor"]
    end
    subgraph JACK["JACK (jack_bridge_3pin)"]
        JACK_TIP["TIP: Salida Amplificador"]
        JACK_GND["GND: Masa Jack (Sleeve)"]
        JACK_PTE["PTE: Masa Puente/Carcasas"]
    end
    subgraph C1["C1 (47nF)"]
        C1_1["Pata 1"]
        C1_2["Pata 2"]
    end
    BUS_HOT(("HOT (Verde)"))
    MIC_V --- BUS_HOT
    DPDT_B2 --- BUS_HOT
    VOL_V3 --- BUS_HOT
    TONO_T2 --- BUS_HOT
    MIC_R ---|"N_FIN (Rojo)"| DPDT_C1
    MIC_B ---|"S_FIN (Blanco)"| DPDT_C2
    BUS_GND(("GND (Negro)"))
    MIC_N --- BUS_GND
    MIC_M --- BUS_GND
    DPDT_A2 --- BUS_GND
    VOL_V1 --- BUS_GND
    JACK_GND --- BUS_GND
    JACK_PTE --- BUS_GND
    C1_2 --- BUS_GND
    DPDT_A1 ---|"SERIE_LINK (Amarillo)"| DPDT_B1
    VOL_V2 ---|"OUT (Azul)"| JACK_TIP
    TONO_T1 ---|"TONE_CAP (Naranja)"| C1_1
```
