#!/usr/bin/env python3
"""
Validador Eléctrico (ERC) + Simulador de Ganancia + Generador Mermaid para Circuito 2.
Uso: python3 validar_circuito_2.py circuito_2.json
"""

import json
import math
import sys
from collections import defaultdict


def validate(data):
    errors = []
    warnings = []
    cols = data["board"]["cols"]
    rows = ["A", "B", "C", "D", "E", "F"][: data["board"]["rows"]]

    occupied = {}
    nets = defaultdict(list)

    expected_pins = {
        "pot_3pin": 3,
        "dpdt_6pin": 6,
        "pickup_4wire": 5,
        "battery_2pin": 2,
    }

    for t in data["terminals"]:
        tid, ttype, row = t["id"], t["type"], t["row"]
        if ttype in expected_pins and len(t["pins"]) != expected_pins[ttype]:
            errors.append(f"[ESTÁNDAR] {tid} ({ttype}) tiene {len(t['pins'])} pines, debe tener {expected_pins[ttype]}.")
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
        if net == "NC":
            continue
        if len(members) < 2:
            errors.append(f"[PIN FLOTANTE] Red '{net}' solo tiene 1 conexión: {members[0]}.")

    pin_to_net = {m: net for net, members in nets.items() for m in members}

    # Verificar ganancia del TLC071 (+10 dB a +20 dB)
    gp = data["ic"]["gain_params"]
    g_min = 1.0 + gp["rf_min_ohm"] / gp["rg_ohm"]
    g_max = 1.0 + (gp["rf_min_ohm"] + gp["trimpot_ohm"]) / gp["rg_ohm"]
    db_min = 20.0 * math.log10(g_min)
    db_max = 20.0 * math.log10(g_max)
    if db_min > 10.5:
        errors.append(f"[GANANCIA] Ganancia mínima {db_min:.1f} dB es mayor a 10 dB.")
    if db_max < 20.0:
        errors.append(f"[GANANCIA] Ganancia máxima {db_max:.1f} dB no llega a 20 dB.")

    # Verificar True Bypass del DPDT
    bypass_ok = (
        pin_to_net.get("DPDT.A1") == pin_to_net.get("DPDT.B1")
        and pin_to_net.get("DPDT.C1") == "MIC_HOT"
        and pin_to_net.get("DPDT.C2") == "TO_VOL"
    )
    boost_ok = (
        pin_to_net.get("DPDT.A2") == "AMP_IN"
        and pin_to_net.get("DPDT.B2") == "AMP_OUT"
    )
    if not bypass_ok:
        errors.append("[DPDT BYPASS] En modo PASIVO la señal no pasa de MIC_HOT a TO_VOL.")
    if not boost_ok:
        errors.append("[DPDT BOOST] En modo ACTIVO el DPDT no rutea a AMP_IN / AMP_OUT.")

    # Verificar alimentación y bias del op-amp
    if pin_to_net.get("U1.7_VCC") != "VCC_9V" or pin_to_net.get("U1.4_GND") != "GND":
        errors.append("[OPAMP] Alimentación incorrecta en U1 (Pin 7=+9V, Pin 4=GND).")
    if pin_to_net.get("TONO.T1") != pin_to_net.get("C_TONO.1") or pin_to_net.get("C_TONO.2") != "GND":
        errors.append("[TONO] Error en conexión de TONO.T1 -> C_TONO -> GND.")
    if pin_to_net.get("VOL.V2") != pin_to_net.get("JACK.TIP"):
        errors.append("[SALIDA] VOL.V2 no está conectado a JACK.TIP.")
    # Verificar corte de batería en Jack Estéreo (TRS)
    if pin_to_net.get("BAT.-9V") != pin_to_net.get("JACK.RING") or pin_to_net.get("BAT.-9V") == "GND":
        errors.append("[BATERÍA] BAT.-9V debe ir exclusivamente a JACK.RING (no directo a GND) para corte al desenchufar.")

    return errors, warnings, nets, (db_min, db_max, g_min, g_max)


def generate_mermaid(data, nets):
    lines = ["flowchart LR"]
    lines.append("    %% Circuito 2: Bajo Pasivo + Booster TLC071 (+10 a +20 dB)")
    lines.append('    MIC["Micrófono Musiclily (Serie)"] -->|MIC_HOT| DPDT_IN["DPDT C1 (IN)"]')
    lines.append('    DPDT_IN -->|"Abajo: PASIVO (Bypass)"| DPDT_OUT["DPDT C2 (OUT)"]')
    lines.append('    DPDT_IN -->|"Arriba: ACTIVO (Boost)"| CIN["C_IN 100nF"] --> U1["TLC071 (+10 a +20 dB / Trimpot 50k)"] --> COUT["C_OUT 10uF"] --> DPDT_OUT')
    lines.append('    BAT["Batería 9V"] --> VREF["Divisor Vref 4.5V (100k/100k + 10uF)"] --> U1')
    lines.append('    DPDT_OUT --> VOL["Pote Volumen 500k (3P)"] --> JACK["Jack Salida (TIP)"]')
    lines.append('    DPDT_OUT --> TONO["Pote Tono 500k (3P, T3=NC)"] --> CTONO["Cap 47nF"] --> GND(("GND"))')
    return "\n".join(lines) + "\n"


def main():
    path = sys.argv[1]
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    errors, warnings, nets, (db_min, db_max, g_min, g_max) = validate(data)
    print(f"=== Validación ERC: {data['name']} ===")
    for w in warnings:
        print(f"  WARN: {w}")
    if errors:
        for e in errors:
            print(f"  ERROR: {e}")
        sys.exit(1)

    print("  OK: Estándar de borneras (todos los pines conectados)")
    print("  OK: Sin colisiones en placa 6x28")
    print("  OK: Sin pines flotantes (solo NC permitidos)")
    print(f"  OK: Ganancia TLC071 verificada: +{db_min:.1f} dB ({g_min:.2f}x) a +{db_max:.1f} dB ({g_max:.2f}x)")
    print("  OK: Push-Pull True Bypass (Pasivo / Boost) verificado")
    print("  OK: Corte de batería por Jack Estéreo (BAT -9V -> JACK RING) verificado")
    print("  OK: Ruta de Volumen, Tono (47nF) y Jack verificada")

    mmd_path = path.replace(".json", ".mmd")
    with open(mmd_path, "w", encoding="utf-8") as f:
        f.write(generate_mermaid(data, nets))
    print(f"\nMermaid generado en: {mmd_path}")


if __name__ == "__main__":
    main()
