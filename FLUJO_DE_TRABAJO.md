# Estándar y Flujo de Trabajo — Circuitos Plug & Play para Bajo

Este documento define las reglas estándar del proyecto para diseñar, validar y documentar cada circuito en placas experimentales de **2×8 cm (6×28 islas + 4 pads de borde)**.

---

## 1. Estándar de Hardware (Plug & Play)

- **Placa base:** Perfboard verde 2×8 cm (`6 filas A–F` × `28 columnas 1–28`, más `4 pads` grandes en cada extremo).
- **Borneras completas obligatorias:**
  - **Potenciómetros:** siempre a bornera de **3 pines** (incluso si un pin queda `NC` / sin conexión en la placa).
  - **Switch Push-Pull (DPDT):** siempre a bornera de **6 pines** (`A1, C1, A2, B1, C2, B2`).
  - **Micrófono 4-wire + malla:** bornera de **5 pines** (`V, R, B, N, M`).
  - **Jack + Masa de puente/carcasas:** bornera de **3 pines** (`TIP, GND, PTE`).
- **Código de colores estándar para puentes:**
  - **Verde:** Bus `HOT` (Señal caliente)
  - **Negro:** Bus `GND` (Masa común)
  - **Azul:** `OUT` (Salida al Jack `TIP`)
  - **Naranja:** Filtro de tono (al capacitor)
  - **Rojo / Blanco:** Conexiones internas de bobinas (`N-Finish` / `S-Finish`)
  - **Amarillo:** Puentes de conmutación (ej. puente `SERIE` en DPDT)
  - **Gris punteado:** Pin `NC` (conectado a bornera por estándar, sin puente en placa)

---

## 2. Flujo de Trabajo para cada nuevo circuito (`circuito N`)

1. **Definir el Netlist (`circuito_N.json`):**
   - Declarar todas las borneras con sus pines, coordenadas `(col, row)` y nombre de red (`net`).
   - Declarar componentes montados en placa (capacitores, resistencias, etc.).
2. **Validar eléctricamente (ERC):**
   ```bash
   python3 "circuito 1/validar_circuito.py" "circuito N/circuito_N.json"
   ```
   El validador comprueba automáticamente:
   - Cumplimiento del estándar de borneras (todos los pines conectados).
   - Sin colisiones físicas en la grilla `6×28`.
   - Sin pines flotantes (salvo `NC` explícito).
   - Simulación de modos del Push-Pull (`SERIE` y `PARALELO`).
   - Rutas de señal (`Volumen -> Jack`) y tono (`Tono -> Capacitor -> GND`).
3. **Revisar el grafo Mermaid (`circuito_N.mmd`):**
   - Se genera automáticamente cuando el validador pasa sin errores.
4. **Generar el diagrama visual exacto (`.svg`):**
   - Una vez validado el `.json`, se genera el plano vectorial exacto de la placa `6×28`.

---

## 3. Índice de circuitos

- **[Circuito 1](./circuito%201/README.md):** Bajo Pasivo (1× Humbucker Musiclily 4-wire + Volumen + Tono 47nF + Push-Pull Serie/Paralelo).
- **[Circuito 2](./circuito%202/README.md):** Bajo Pasivo + Booster `TLC071` (+10 a +20 dB con Trimpot 50kΩ) + Push-Pull True Bypass + Corte de batería en Jack TRS.
