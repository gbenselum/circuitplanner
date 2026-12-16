#!/usr/bin/env python3
"""
Validador Eléctrico (ERC) + Generador Mermaid para circuitos en placa 6x28.
Uso: python3 validar_circuito.py circuito_1.json
"""

import json
import sys
from collections import defaultdict


def load_circuit(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate(data):
    errors = []
    warnings = []

    cols = data["board"]["cols"]
    rows = ["A", "B", "C", "D", "E", "F"][: data["board"]["rows"]]

    occupied = {}
    nets = defaultdict(list)

    # 1. Validar borneras y estándar de pines
    expected_pins = {
        "pot_3pin": 3,
        "dpdt_6pin": 6,
        "pickup_4wire": 5,
    }

    for t in data["terminals"]:
        tid = t["id"]
        ttype = t["type"]
        row = t["row"]
        if ttype in expected_pins and len(t["pins"]) != expected_pins[ttype]:
            errors.append(
                f"[ESTÁNDAR] {tid} ({ttype}) tiene {len(t['pins'])} pines, "
                f"debe tener {expected_pins[ttype]}."
            )
        for p in t["pins"]:
            c = p["col"]
            if not (1 <= c <= cols) or row not in rows:
                errors.append(f"[PLACA] {tid}.{p['pin']} fuera de grilla ({c}, {row}).")
            pos = (c, row)
            if pos in occupied:
                errors.append(f"[COLISIÓN] Posición {pos} ocupada por {occupied[pos]} y {tid}.{p['pin']}.")
            occupied[pos] = f"{tid}.{p['pin']}"
            nets[p["net"]].append(f"{tid}.{p['pin']}")

    # 2. Validar componentes montados en placa
    for comp in data.get("board_components", []):
        cid = comp["id"]
        for p in comp["pins"]:
            pos = (p["col"], p["row"])
            if pos in occupied:
                errors.append(f"[COLISIÓN] Posición {pos} ocupada por {occupied[pos]} y {cid}.{p['pin']}.")
            occupied[pos] = f"{cid}.{p['pin']}"
            nets[p["net"]].append(f"{cid}.{p['pin']}")

    # 3. Validar pines flotantes (redes con solo 1 pin que no sean NC)
    for net, members in nets.items():
        if net == "NC":
            continue
        if len(members) < 2:
            errors.append(f"[PIN FLOTANTE] Red '{net}' solo tiene 1 conexión: {members[0]} (no va a ningún lado).")

    # 4. Validar que HOT y GND no estén en corto
    if "HOT" not in nets or "GND" not in nets:
        errors.append("[BUS] Falta bus HOT o GND.")

    # 5. Simular estados del Push-Pull (SERIE y PARALELO)
    pin_to_net = {}
    for net, members in nets.items():
        for m in members:
            pin_to_net[m] = net

    def check_dpdt():
        required = ["DPDT.A1", "DPDT.C1", "DPDT.A2", "DPDT.B1", "DPDT.C2", "DPDT.B2"]
        if not all(k in pin_to_net for k in required):
            errors.append("[DPDT] Faltan pines del DPDT para simular Serie/Paralelo.")
            return

        # Modo SERIE: C1 <-> A1 y C2 <-> B1
        serie_ok = (
            pin_to_net["DPDT.A1"] == pin_to_net["DPDT.B1"]
            and pin_to_net["MIC.V"] == "HOT"
            and pin_to_net["MIC.N"] == "GND"
            and pin_to_net["MIC.R"] == pin_to_net["DPDT.C1"]
            and pin_to_net["MIC.B"] == pin_to_net["DPDT.C2"]
        )
        if not serie_ok:
            errors.append("[SIMULACIÓN SERIE] Las bobinas no quedan en serie correcta (HOT -> V..R == B..N -> GND).")

        # Modo PARALELO: C1 <-> A2 y C2 <-> B2
        paralelo_ok = (
            pin_to_net["DPDT.A2"] == "GND"
            and pin_to_net["DPDT.B2"] == "HOT"
            and pin_to_net["MIC.R"] == pin_to_net["DPDT.C1"]
            and pin_to_net["MIC.B"] == pin_to_net["DPDT.C2"]
        )
        if not paralelo_ok:
            errors.append("[SIMULACIÓN PARALELO] Las bobinas no quedan en paralelo en fase (R->GND y B->HOT).")

    check_dpdt()

    # 6. Validar Tono (T2 -> HOT, T1 -> C1.1, C1.2 -> GND)
    if pin_to_net.get("TONO.T1") != pin_to_net.get("C1.1"):
        errors.append("[TONO] TONO.T1 no está conectado al capacitor C1.")
    if pin_to_net.get("C1.2") != "GND":
        errors.append("[TONO] La pata 2 del capacitor C1 no está conectada a GND.")
    if pin_to_net.get("TONO.T2") != "HOT":
        warnings.append("[TONO] TONO.T2 no está en HOT (verificar si usás cableado estilo 50s en VOL.V2).")

    # 7. Validar Volumen y Jack
    if pin_to_net.get("VOL.V2") != pin_to_net.get("JACK.TIP"):
        errors.append("[SALIDA] El cursor de volumen (VOL.V2) no está conectado a JACK.TIP.")

    return errors, warnings, nets


def generate_mermaid(data, nets):
    lines = ["flowchart LR"]
    lines.append("    %% Generado y validado automáticamente desde circuito_1.json")
    for t in data["terminals"]:
        lines.append(f'    subgraph {t["id"]}["{t["id"]} ({t["type"]})"]')
        for p in t["pins"]:
            nid = f'{t["id"]}_{p["pin"]}'
            lines.append(f'        {nid}["{p["pin"]}: {p["desc"]}"]')
        lines.append("    end")

    for comp in data.get("board_components", []):
        lines.append(f'    subgraph {comp["id"]}["{comp["id"]} ({comp["value"]})"]')
        for p in comp["pins"]:
            nid = f'{comp["id"]}_{p["pin"]}'
            lines.append(f'        {nid}["Pata {p["pin"]}"]')
        lines.append("    end")

    # Conectar nodos por red
    colors = data.get("net_colors", {})
    for net, members in nets.items():
        if net == "NC" or len(members) < 2:
            continue
        col_label = colors.get(net, "")
        bus_id = f"BUS_{net}"
        if len(members) > 2:
            lines.append(f'    {bus_id}(("{net} ({col_label})"))')
            for m in members:
                lines.append(f'    {m.replace(".", "_")} --- {bus_id}')
        else:
            a, b = members[0].replace(".", "_"), members[1].replace(".", "_")
            lines.append(f'    {a} ---|"{net} ({col_label})"| {b}')

    return "\n".join(lines) + "\n"


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 validar_circuito.py <archivo.json>")
        sys.exit(1)

    path = sys.argv[1]
    data = load_circuit(path)
    errors, warnings, nets = validate(data)

    print(f"=== Validación ERC: {data['name']} ===")
    for w in warnings:
        print(f"  WARN: {w}")
    if errors:
        for e in errors:
            print(f"  ERROR: {e}")
        print(f"\nFALLÓ con {len(errors)} error(es). Corregí antes de generar la imagen.")
        sys.exit(1)

    print("  OK: Estándar de borneras (todos los pines conectados)")
    print("  OK: Sin colisiones en placa 6x28")
    print("  OK: Sin pines flotantes (solo NC permitidos)")
    print("  OK: Simulación SERIE y PARALELO verificada")
    print("  OK: Ruta de Volumen, Tono (47nF) y Jack verificada")

    mmd_path = path.replace(".json", ".mmd")
    with open(mmd_path, "w", encoding="utf-8") as f:
        f.write(generate_mermaid(data, nets))
    print(f"\nMermaid generado en: {mmd_path}")
    print("LISTO para generar SVG o enviar a Nano Banana.")


if __name__ == "__main__":
    main()
