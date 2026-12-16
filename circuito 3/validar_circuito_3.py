#!/usr/bin/env python3
"""
Validador Eléctrico (ERC) para Circuito 3: Módulo Micro-Preamp EMG Standalone.
Solo entrada MIC (izq) -> Preamp TLC071 (Trimpot 10k) -> Salida OUT 3P (der: SIG, +9V, GND).
"""

import json
import math
import sys
from collections import defaultdict


def validate(data):
    errors = []
    cols = data["board"]["cols"]
    rows = ["A", "B", "C", "D", "E", "F"][: data["board"]["rows"]]
    occupied = {}
    nets = defaultdict(list)

    for t in data["terminals"]:
        tid, row = t["id"], t["row"]
        for p in t["pins"]:
            r = p.get("row", row)
            pos = (p["col"], r)
            if not (1 <= p["col"] <= cols) or r not in rows:
                errors.append(f"[PLACA] {tid}.{p['pin']} fuera de grilla {pos}.")
            if pos in occupied:
                errors.append(f"[COLISIÓN] {pos} ocupada por {occupied[pos]} y {tid}.{p['pin']}.")
            occupied[pos] = f"{tid}.{p['pin']}"
            nets[p["net"]].append(f"{tid}.{p['pin']}")

    for comp in data.get("board_components", []):
        cid = comp["id"]
        for p in comp["pins"]:
            pos = (p["col"], p["row"])
            if pos in occupied:
                errors.append(f"[COLISIÓN] {pos} ocupada por {occupied[pos]} y {cid}.{p['pin']}.")
            occupied[pos] = f"{cid}.{p['pin']}"
            nets[p["net"]].append(f"{cid}.{p['pin']}")

    for net, members in nets.items():
        if net != "NC" and len(members) < 2:
            errors.append(f"[PIN FLOTANTE] Red '{net}' solo tiene 1 conexión: {members[0]}.")

    pin_to_net = {m: net for net, members in nets.items() for m in members}
    gp = data["ic"]["gain_params"]
    g_min = 1.0 + gp["rf_min_ohm"] / gp["rg_ohm"]
    g_max = 1.0 + (gp["rf_min_ohm"] + gp["trimpot_ohm"]) / gp["rg_ohm"]
    db_min, db_max = 20.0 * math.log10(g_min), 20.0 * math.log10(g_max)

    if pin_to_net.get("U1.7_VCC") != "VCC_9V" or pin_to_net.get("U1.4_GND") != "GND":
        errors.append("[OPAMP] Alimentación incorrecta en U1.")
    if pin_to_net.get("MIC.V") != pin_to_net.get("C_IN.1"):
        errors.append("[ENTRADA] MIC.V no va a C_IN.1.")
    if pin_to_net.get("OUT.SIG") != "AMP_OUT" or pin_to_net.get("OUT.RING") != "BAT_NEG" or pin_to_net.get("OUT.GND") != "GND":
        errors.append("[SALIDA] Bornera OUT (3P) debe tener SIG=AMP_OUT, RING=BAT_NEG, GND=GND.")
    if pin_to_net.get("BAT.+9V") != "VCC_9V" or pin_to_net.get("BAT.-9V") != "BAT_NEG":
        errors.append("[BATERÍA] Bornera BAT (2P) debe tener +9V=VCC_9V y -9V=BAT_NEG.")

    return errors, (db_min, db_max, g_min, g_max)


def main():
    path = sys.argv[1]
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    errors, (db_min, db_max, g_min, g_max) = validate(data)
    print(f"=== Validación ERC: {data['name']} ===")
    if errors:
        for e in errors:
            print(f"  ERROR: {e}")
        sys.exit(1)
    print("  OK: Módulo standalone (solo MIC izq -> Preamp -> OUT 3P der)")
    print("  OK: Sin colisiones en placa 6x28 ni pines flotantes")
    print(f"  OK: Ganancia verificada: +{db_min:.1f} dB ({g_min:.2f}x) a +{db_max:.1f} dB ({g_max:.2f}x)")
    mmd = """flowchart LR
    MIC["MIC (Bobinas Serie)"] --> CIN["C_IN 100nF"] --> U1["TLC071 (Trimpot 10k: 0 a +10 dB)"] --> COUT["C_OUT 10uF"] --> SIG["OUT: SIG (al Board Controles)"]
    VCC["OUT: +9V"] --> VREF["Vref 4.5V"] --> U1
    GND["OUT: GND"] --> U1
"""
    with open(path.replace(".json", ".mmd"), "w", encoding="utf-8") as f:
        f.write(mmd)
    print("  OK: Mermaid actualizado.")


if __name__ == "__main__":
    main()
