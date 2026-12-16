"""Pydantic parser for circuito_N.json, BOM generator, and build step planner."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

ROW_LABELS = ["A", "B", "C", "D", "E", "F"]
ROW_TO_IDX = {r: i for i, r in enumerate(ROW_LABELS)}

DUPONT_RAINBOW = [
    ("Negro", "#18181B"),
    ("Marrón", "#78350F"),
    ("Rojo", "#DC2626"),
    ("Naranja", "#EA580C"),
    ("Amarillo", "#EAB308"),
    ("Verde", "#16A34A"),
    ("Azul", "#2563EB"),
    ("Violeta", "#7C3AED"),
    ("Gris", "#6B7280"),
    ("Blanco", "#F4F4F5"),
]


class BoardConfig(BaseModel):
    cols: int = 28
    rows: int = 6
    edge_pads_per_side: int = 4


class PinSpec(BaseModel):
    pin: str
    col: int
    row: str | None = None
    desc: str = ""
    net: str = "NC"


class TerminalSpec(BaseModel):
    id: str
    type: str
    value: str | None = None
    row: str = "A"
    pins: list[PinSpec] = Field(default_factory=list)


class ComponentSpec(BaseModel):
    id: str
    type: str
    value: str = ""
    pins: list[PinSpec] = Field(default_factory=list)


class CircuitSpec(BaseModel):
    name: str
    board: BoardConfig = Field(default_factory=BoardConfig)
    ic: dict[str, Any] | None = None
    standard: dict[str, Any] = Field(default_factory=dict)
    terminals: list[TerminalSpec] = Field(default_factory=list)
    board_components: list[ComponentSpec] = Field(default_factory=list)
    net_colors: dict[str, str] = Field(default_factory=dict)


class ResolvedPad(BaseModel):
    col: int
    row: str
    net: str
    owner_id: str
    pin_name: str
    desc: str = ""

    @property
    def coord(self) -> str:
        return f"{self.row}{self.col}"

    @property
    def key(self) -> tuple[int, str]:
        return (self.col, self.row)


class BOMItem(BaseModel):
    category: str
    value: str
    qty: int
    refs: list[str]


class BuildStep(BaseModel):
    index: int
    phase: int
    title: str
    subtitle: str
    side: Literal["FRENTE", "REVERSO"]
    kind: Literal["rail", "socket", "resistor", "capacitor", "trimpot", "terminal", "jumper", "ic_insert"]
    ref_id: str
    pads: list[tuple[int, str]]
    net: str | None = None
    notes: str = ""
    completed: bool = False


class CircuitModel:
    """Loaded circuit with netlist, BOM, and ordered build steps."""

    def __init__(self, json_path: Path) -> None:
        self.json_path = json_path
        self.folder = json_path.parent
        raw = json.loads(json_path.read_text(encoding="utf-8"))
        self.spec = CircuitSpec.model_validate(raw)

        svg_candidates = sorted(self.folder.glob("*_diagrama.svg"))
        self.svg_path: Path | None = svg_candidates[0] if svg_candidates else None

        self.pads: list[ResolvedPad] = []
        self.pad_to_net: dict[tuple[int, str], str] = {}
        self.pad_to_info: dict[tuple[int, str], ResolvedPad] = {}
        self.net_to_pads: dict[str, list[tuple[int, str]]] = defaultdict(list)

        self._resolve_pads()
        self.bom: list[BOMItem] = self._build_bom()
        self.steps: list[BuildStep] = self._build_steps()

    @property
    def short_name(self) -> str:
        return self.folder.name.capitalize()

    def _resolve_pads(self) -> None:
        for term in self.spec.terminals:
            for p in term.pins:
                row = (p.row or term.row or "A").upper()
                rp = ResolvedPad(
                    col=p.col,
                    row=row,
                    net=p.net,
                    owner_id=term.id,
                    pin_name=p.pin,
                    desc=p.desc,
                )
                self._register_pad(rp)

        for comp in self.spec.board_components:
            for p in comp.pins:
                row = (p.row or "A").upper()
                rp = ResolvedPad(
                    col=p.col,
                    row=row,
                    net=p.net,
                    owner_id=comp.id,
                    pin_name=p.pin,
                    desc=p.desc,
                )
                self._register_pad(rp)

        # Include standard rails in net_to_pads for continuity highlighting
        has_vcc = "VCC_9V" in self.net_to_pads
        for col in range(1, self.spec.board.cols + 1):
            key_gnd = (col, "F")
            if key_gnd not in self.pad_to_net:
                self.pad_to_net[key_gnd] = "GND"
            if key_gnd not in self.net_to_pads["GND"]:
                self.net_to_pads["GND"].append(key_gnd)

        if has_vcc:
            for col in range(1, min(26, self.spec.board.cols) + 1):
                key_vcc = (col, "E")
                if key_vcc not in self.pad_to_net:
                    self.pad_to_net[key_vcc] = "VCC_9V"
                if key_vcc not in self.net_to_pads["VCC_9V"]:
                    self.net_to_pads["VCC_9V"].append(key_vcc)

    def _register_pad(self, rp: ResolvedPad) -> None:
        self.pads.append(rp)
        self.pad_to_net[rp.key] = rp.net
        self.pad_to_info[rp.key] = rp
        if rp.net and rp.net != "NC":
            if rp.key not in self.net_to_pads[rp.net]:
                self.net_to_pads[rp.net].append(rp.key)

    def _build_bom(self) -> list[BOMItem]:
        grouped: dict[tuple[str, str], list[str]] = defaultdict(list)
        for comp in self.spec.board_components:
            cat = comp.type.replace("_", " ").title()
            grouped[(cat, comp.value or comp.type)].append(comp.id)
        for term in self.spec.terminals:
            cat = f"Bornera {len(term.pins)}P"
            val = term.value or term.type
            grouped[(cat, val)].append(term.id)
        items = [
            BOMItem(category=cat, value=val, qty=len(refs), refs=refs)
            for (cat, val), refs in grouped.items()
        ]
        return sorted(items, key=lambda x: (x.category, x.value))

    def _build_steps(self) -> list[BuildStep]:
        steps: list[BuildStep] = []
        idx = 1

        def add_step(**kwargs: Any) -> None:
            nonlocal idx
            steps.append(BuildStep(index=idx, **kwargs))
            idx += 1

        # Fase 1: Rieles en reverso
        add_step(
            phase=1,
            title="Riel GND (Fila F)",
            subtitle="Estañar bus continuo Cols 1–28 en reverso",
            side="REVERSO",
            kind="rail",
            ref_id="RAIL_GND",
            pads=[(c, "F") for c in range(1, self.spec.board.cols + 1)],
            net="GND",
            notes="Usar alambre desnudo o estaño continuo en Fila F (Negro).",
        )
        if "VCC_9V" in self.net_to_pads:
            add_step(
                phase=1,
                title="Riel +9V (Fila E)",
                subtitle="Estañar bus continuo Cols 1–26 en reverso",
                side="REVERSO",
                kind="rail",
                ref_id="RAIL_VCC",
                pads=[(c, "E") for c in range(1, min(26, self.spec.board.cols) + 1)],
                net="VCC_9V",
                notes="Riel positivo +9V en Fila E (Rojo). No unir con Fila F.",
            )

        # Fase 2: Zócalo DIP-8 (sin IC) y resistencias
        dip_ics = [c for c in self.spec.board_components if "dip" in c.type.lower() or "opamp" in c.type.lower()]
        for ic in dip_ics:
            pads = [(p.col, (p.row or "A").upper()) for p in ic.pins]
            add_step(
                phase=2,
                title=f"Zócalo DIP-8 ({ic.id})",
                subtitle="Soldar zócalo VACÍO — muesca a la izquierda",
                side="FRENTE",
                kind="socket",
                ref_id=f"{ic.id}_SOCKET",
                pads=pads,
                notes="NO insertar todavía el IC. Verificar orientación de la muesca.",
            )

        resistors = [c for c in self.spec.board_components if "resistor" in c.type.lower()]
        for r in resistors:
            pads = [(p.col, (p.row or "A").upper()) for p in r.pins]
            coords = " – ".join(f"{row}{col}" for col, row in pads)
            add_step(
                phase=2,
                title=f"{r.id} ({r.value})",
                subtitle=f"Resistencia en {coords}",
                side="FRENTE",
                kind="resistor",
                ref_id=r.id,
                pads=pads,
            )

        # Fase 3: Capacitores (poliéster primero, luego electrolíticos)
        caps = [c for c in self.spec.board_components if "capacitor" in c.type.lower()]
        poly_caps = [c for c in caps if "uf" not in c.value.lower() and "µf" not in c.value.lower()]
        elec_caps = [c for c in caps if c not in poly_caps]

        for c in poly_caps:
            pads = [(p.col, (p.row or "A").upper()) for p in c.pins]
            coords = " – ".join(f"{row}{col}" for col, row in pads)
            add_step(
                phase=3,
                title=f"{c.id} ({c.value})",
                subtitle=f"Capacitor poliéster en {coords}",
                side="FRENTE",
                kind="capacitor",
                ref_id=c.id,
                pads=pads,
            )
        for c in elec_caps:
            pads = [(p.col, (p.row or "A").upper()) for p in c.pins]
            pol_info = ", ".join(f"{p.pin}:{p.row}{p.col}" for p in c.pins)
            add_step(
                phase=3,
                title=f"{c.id} ({c.value})",
                subtitle=f"Electrolítico ({pol_info})",
                side="FRENTE",
                kind="capacitor",
                ref_id=c.id,
                pads=pads,
                notes="Verificar polaridad (+ / -) antes de soldar.",
            )

        # Fase 4: Trimpots y otros componentes altos + Borneras
        handled_ids = {c.id for c in dip_ics + resistors + caps}
        other_comps = [c for c in self.spec.board_components if c.id not in handled_ids]
        for c in other_comps:
            pads = [(p.col, (p.row or "A").upper()) for p in c.pins]
            coords = ", ".join(f"{row}{col}" for col, row in pads)
            add_step(
                phase=4,
                title=f"{c.id} ({c.value or c.type})",
                subtitle=f"Pads: {coords}",
                side="FRENTE",
                kind="trimpot",
                ref_id=c.id,
                pads=pads,
            )

        rainbow_offset = 0
        for term in self.spec.terminals:
            pads = [(p.col, (p.row or term.row or "A").upper()) for p in term.pins]
            coords = ", ".join(f"{row}{col}" for col, row in pads)
            if term.id.upper() == "MIC":
                note = "Código de colores original Musiclily (V, R, B, N, M)."
            else:
                colors = [
                    DUPONT_RAINBOW[(rainbow_offset + i) % len(DUPONT_RAINBOW)][0]
                    for i in range(len(term.pins))
                ]
                rainbow_offset += len(term.pins)
                note = f"Cinta Dupont Rainbow: {' → '.join(colors)}"
            add_step(
                phase=4,
                title=f"Bornera {term.id} ({len(term.pins)}P)",
                subtitle=f"Pads: {coords}",
                side="FRENTE",
                kind="terminal",
                ref_id=term.id,
                pads=pads,
                notes=note,
            )

        # Fase 5: Puentes de señal en reverso (por red)
        for net, pads in sorted(self.net_to_pads.items()):
            if net in ("GND", "VCC_9V", "NC"):
                continue
            if len(pads) < 2:
                continue
            coords = " ↔ ".join(f"{row}{col}" for col, row in pads)
            add_step(
                phase=5,
                title=f"Puente {net}",
                subtitle=coords,
                side="REVERSO",
                kind="jumper",
                ref_id=f"NET_{net}",
                pads=pads,
                net=net,
                notes="Verificar continuidad y ausencia de cortos con pads vecinos.",
            )

        # Fase 6: Inserción del IC en zócalo DIP-8
        for ic in dip_ics:
            pads = [(p.col, (p.row or "A").upper()) for p in ic.pins]
            add_step(
                phase=6,
                title=f"Insertar IC {ic.id} ({ic.value})",
                subtitle="Colocar en zócalo DIP-8 con muesca a la izquierda",
                side="FRENTE",
                kind="ic_insert",
                ref_id=f"{ic.id}_INSERT",
                pads=pads,
                notes="Verificar +9V y GND antes de insertar el integrado.",
            )

        return steps

    def check_trs_battery_rule(self) -> tuple[bool, str]:
        """Validate that BAT -9V (BAT_NEG) is not shorted directly to GND."""
        bat_neg_pads = self.net_to_pads.get("BAT_NEG", [])
        if not bat_neg_pads:
            return True, "Circuito pasivo (sin batería 9V)."
        gnd_pads = set(self.net_to_pads.get("GND", []))
        overlap = [p for p in bat_neg_pads if p in gnd_pads]
        if overlap:
            return False, f"CORTO CRÍTICO: BAT_NEG unido a GND en {overlap}"
        return True, "Corte TRS OK: BAT -9V → JACK RING aislado de GND."


def discover_circuits(repo_root: Path | None = None) -> list[CircuitModel]:
    """Scan repo_root/circuito */circuito_*.json and return loaded CircuitModel list."""
    root = repo_root or Path(__file__).resolve().parents[2]
    json_files = sorted(root.glob("circuito */circuito_*.json"))
    models: list[CircuitModel] = []
    for jf in json_files:
        try:
            models.append(CircuitModel(jf))
        except Exception as exc:
            print(f"[circuit_model] Error loading {jf}: {exc}")
    return models
