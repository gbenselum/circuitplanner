# Circuito 2: Bajo Pasivo + Booster TLC071 (+10 a +20 dB) con Push-Pull True Bypass

Circuito modular en placa experimental de **2×8 cm (6×28 islas + 4 pads de borde)** siguiendo el [Estándar Plug & Play](../README.md).

![Diagrama Circuito 2](./circuito_2_diagrama.svg)

- **Perilla Abajo (PASIVO / True Bypass):** Señal directa del micrófono (en serie) a Volumen y Tono. Funciona incluso sin batería de 9V.
- **Perilla Arriba (ACTIVO / Boost):** Activa el amplificador operacional **`TLC071`** (o `TL071` en zócalo DIP-8) con ganancia ajustable de **+10 dB a +22,8 dB** mediante un **trimpot de 50 kΩ**.
- **Corte de batería automático:** Utiliza un **Jack Estéreo (TRS 1/4")** donde el negativo de la batería (`BAT -9V`) va al `RING`. Al enchufar un cable mono de bajo, `RING` se une a `SLEEVE (GND)` y enciende el booster; al desenchufar, la batería se desconecta.

---

## 1. Sobre el IC: ¿`TLC071` o `TL071`?

- **`TLC071` (CMOS/LinCMOS, DIP-8):** Excelente elección para 9V. Tiene salida casi rail-to-rail, muy bajo ruido y soporta alimentación simple desde 4,5V hasta 16V. *(Nota: si tu versión de `TLC071` tiene pin 8 `SHDN`, conectalo a `+9V` para mantenerlo siempre habilitado).*
- **`TL071` (JFET clásico, DIP-8):** También funciona perfectamente en el mismo zócalo DIP-8 (el pin 8 es `NC`).
- **Recomendación:** Soldar un **zócalo DIP-8** en la placa para poder intercambiar `TLC071` y `TL071` sin desoldar.

---

## 2. Cálculo de ganancia (+10 a +20 dB)

Configuración no inversora con tierra virtual (`Vref = 4,5V`):

$$G = 1 + \frac{R_f + R_{\text{trim}}}{R_g}$$

Con `R_g = 4,7 kΩ`, `R_f = 10 kΩ` y `Trimpot = 50 kΩ (lineal)`:

| Posición del Trimpot | Resistencia total ($R_f + R_{\text{trim}}$) | Ganancia (veces) | Ganancia (dB) |
| :--- | :---: | :---: | :---: |
| **Mínimo (0 Ω)** | `10 kΩ` | `3,13×` | **+9,9 dB** |
| **~65% (~32 kΩ)** | `42 kΩ` | `9,94×` | **+20,0 dB** |
| **Máximo (50 kΩ)** | `60 kΩ` | `13,77×` | **+22,8 dB** |

---

## 3. Materiales necesarios

- **1× Placa experimental 2×8 cm** (6×28 islas + 4 pads de borde).
- **1× IC `TLC071`** (o `TL071`) + **1× Zócalo DIP-8**.
- **1× Trimpot 50 kΩ lineal** (para ajustar el boost entre +10 y +20 dB).
- **Resistencias (1/4 W, 1%):**
  - `2× 100 kΩ` (`R1_VREF`, `R2_VREF` — divisor de 4,5V)
  - `1× 1 MΩ` (`R_BIAS` — impedancia de entrada para bajo pasivo)
  - `1× 4,7 kΩ` (`R_G` — ganancia)
  - `1× 10 kΩ` (`R_F` — ganancia mínima +10 dB)
  - `1× 100 kΩ` (`R_PD` — pull-down anti-pop en la salida)
- **Capacitores:**
  - `1× 100 nF` (`C_IN` — acople de entrada, poliéster)
  - `3× 10 µF / 16V o 25V` (`C_VREF`, `C_G`, `C_OUT` — electrolíticos)
  - `1× 47 nF` (`C_TONO` — capacitor de tono)
- **1× Clip de batería 9V** + **1× Jack Estéreo (TRS 1/4")** para corte de batería.
- **Borneras (Estándar completo):**
  - `MIC` (5 pines), `DPDT` (6 pines), `VOL` (3 pines), `TONO` (3 pines, `T3 = NC`), `BAT` (2 pines), `JACK` (4 pines: `TIP`, `RING`, `GND`, `PTE`).

---

## 4. Validación Eléctrica (ERC) y Diagrama Lógico

Validar el circuito con:

```bash
python3 "circuito 2/validar_circuito_2.py" "circuito 2/circuito_2.json"
```

```mermaid
flowchart LR
    MIC["Micrófono Musiclily (Serie)"] -->|MIC_HOT| DPDT_IN["DPDT C1 (IN)"]
    DPDT_IN -->|"Abajo: PASIVO (Bypass)"| DPDT_OUT["DPDT C2 (OUT)"]
    DPDT_IN -->|"Arriba: ACTIVO (Boost)"| CIN["C_IN 100nF"] --> U1["TLC071 (+10 a +20 dB / Trimpot 50k)"] --> COUT["C_OUT 10uF"] --> DPDT_OUT
    BAT["Batería 9V (+9V)"] --> VREF["Divisor Vref 4.5V (100k/100k + 10uF)"] --> U1
    BAT_NEG["Batería (-9V)"] -->|"Corte al desenchufar"| JACK_RING["Jack TRS: RING"]
    DPDT_OUT --> VOL["Pote Volumen 500k (3P)"] --> JACK_TIP["Jack TRS: TIP"]
    DPDT_OUT --> TONO["Pote Tono 500k (3P, T3=NC)"] --> CTONO["Cap 47nF"] --> GND(("GND / SLEEVE"))
```
