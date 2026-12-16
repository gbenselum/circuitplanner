# Circuito 3: Módulo Micro-Preamp Estilo EMG (Standalone, 0 a +10 dB)

Módulo activo **standalone** y minimalista (**10 componentes**):
- **Izquierda:** Entrada `MIC` (5P).
- **Centro:** Preamp ultra-transparente `TLC071`/`TL071` (en zócalo DIP-8 para prototipo, luego `SOIC-8` dentro de la pastilla) con **único control: Trimpot `10 kΩ`** (`0 dB` a `+9,9 dB`).
- **Derecha (Col 28):** Salida **`OUT` de 3 pines estilo EMG** (`SIG`, `+9V`, `GND`) lista para enchufar al otro board con los controles (Volumen, Tono, Jack TRS).

![Diagrama Circuito 3](./circuito_3_diagrama.svg)

---

## Validación Eléctrica (ERC) y Diagrama Lógico

```bash
python3 "circuito 3/validar_circuito_3.py" "circuito 3/circuito_3.json"
```

```mermaid
flowchart LR
    MIC["MIC (Bobinas Serie)"] --> CIN["C_IN 100nF"] --> U1["TLC071 (Trimpot 10k: 0 a +10 dB)"] --> COUT["C_OUT 10uF"] --> SIG["OUT: SIG (al Board Controles)"]
    VCC["OUT: +9V"] --> VREF["Vref 4.5V"] --> U1
    GND["OUT: GND"] --> U1
```
