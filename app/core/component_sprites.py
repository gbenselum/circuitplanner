"""Flat-design PNG component sprite generator and loader for live AR component mockups."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets" / "components"


def _make_canvas(w: int, h: int) -> np.ndarray:
    """Create a transparent BGRA canvas."""
    return np.zeros((h, w, 4), dtype=np.uint8)


def _draw_opamp_dip8() -> np.ndarray:
    img = _make_canvas(220, 180)
    # Silver pins top & bottom (4 each)
    for i in range(4):
        x = 32 + i * 52
        cv2.rectangle(img, (x - 8, 6), (x + 8, 36), (195, 200, 205, 255), -1)
        cv2.rectangle(img, (x - 8, 144), (x + 8, 174), (195, 200, 205, 255), -1)
    # Matte black DIP-8 body
    cv2.rectangle(img, (16, 30), (204, 150), (34, 34, 38, 245), -1)
    cv2.rectangle(img, (16, 30), (204, 150), (85, 85, 92, 255), 2)
    # Left orientation notch
    cv2.circle(img, (16, 90), 18, (18, 18, 20, 255), -1)
    cv2.circle(img, (16, 90), 18, (110, 110, 115, 255), 2)
    # Pin 1 dot
    cv2.circle(img, (38, 128), 6, (220, 220, 220, 255), -1)
    cv2.putText(img, "DIP-8", (72, 97), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (215, 215, 210, 255), 2, cv2.LINE_AA)
    return img


def _draw_resistor() -> np.ndarray:
    img = _make_canvas(200, 72)
    # Silver axial leads
    cv2.line(img, (8, 36), (192, 36), (205, 210, 215, 255), 6)
    # Classic beige/tan resistor body
    cv2.rectangle(img, (44, 14), (156, 58), (155, 205, 228, 245), -1)
    cv2.rectangle(img, (44, 14), (156, 58), (95, 130, 150, 255), 2)
    # Color bands (Brown, Black, Yellow, Gold)
    bands = [(64, (25, 65, 125)), (86, (30, 30, 30)), (108, (20, 200, 240)), (134, (40, 175, 215))]
    for bx, bgr in bands:
        cv2.rectangle(img, (bx, 15), (bx + 10, 57), (*bgr, 255), -1)
    return img


def _draw_capacitor_poly() -> np.ndarray:
    img = _make_canvas(140, 88)
    # Yellow/amber box film capacitor
    cv2.rectangle(img, (16, 12), (124, 76), (35, 195, 245, 245), -1)
    cv2.rectangle(img, (16, 12), (124, 76), (20, 135, 180, 255), 3)
    cv2.putText(img, "FILM", (42, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (30, 30, 30, 255), 2, cv2.LINE_AA)
    return img


def _draw_capacitor_elec() -> np.ndarray:
    img = _make_canvas(120, 120)
    # Dark blue/black electrolytic cylinder top view
    cv2.circle(img, (60, 60), 48, (95, 45, 22, 245), -1)
    cv2.circle(img, (60, 60), 48, (180, 185, 190, 255), 3)
    # Silver aluminum vent top
    cv2.circle(img, (60, 60), 34, (205, 210, 215, 255), -1)
    cv2.line(img, (38, 60), (82, 60), (140, 145, 150, 255), 2)
    cv2.line(img, (60, 38), (60, 82), (140, 145, 150, 255), 2)
    # Negative stripe on right side
    cv2.rectangle(img, (92, 34), (104, 86), (235, 235, 235, 255), -1)
    cv2.putText(img, "-", (93, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (30, 30, 30, 255), 2, cv2.LINE_AA)
    return img


def _draw_trimpot() -> np.ndarray:
    img = _make_canvas(130, 130)
    # Bourns-style blue trimmer potentiometer
    cv2.rectangle(img, (14, 14), (116, 116), (200, 115, 30, 245), -1)
    cv2.rectangle(img, (14, 14), (116, 116), (130, 70, 15, 255), 3)
    # White adjustment rotor
    cv2.circle(img, (65, 65), 30, (242, 242, 240, 255), -1)
    cv2.line(img, (46, 65), (84, 65), (90, 90, 90, 255), 5)
    cv2.line(img, (65, 46), (65, 84), (90, 90, 90, 255), 5)
    return img


def _draw_terminal_block() -> np.ndarray:
    img = _make_canvas(80, 90)
    # Blue screw terminal block (single pitch cell, tiled/stretched per pin count)
    cv2.rectangle(img, (4, 8), (76, 82), (195, 105, 25, 245), -1)
    cv2.rectangle(img, (4, 8), (76, 82), (120, 60, 10, 255), 2)
    # Silver screw head
    cv2.circle(img, (40, 46), 20, (210, 215, 220, 255), -1)
    cv2.line(img, (26, 46), (54, 46), (80, 85, 90, 255), 4)
    # Wire entry slot at top
    cv2.rectangle(img, (22, 10), (58, 22), (40, 40, 45, 255), -1)
    return img


def _draw_diode() -> np.ndarray:
    img = _make_canvas(180, 72)
    # Axial leads
    cv2.line(img, (8, 36), (172, 36), (205, 210, 215, 255), 5)
    # DO-41 black body
    cv2.rectangle(img, (42, 16), (138, 56), (32, 32, 36, 245), -1)
    cv2.rectangle(img, (42, 16), (138, 56), (95, 95, 100, 255), 2)
    # Silver cathode band on right
    cv2.rectangle(img, (114, 17), (128, 55), (215, 220, 225, 255), -1)
    return img


def _draw_led() -> np.ndarray:
    img = _make_canvas(100, 100)
    # Red 5mm LED top view with flat cathode edge
    cv2.circle(img, (50, 50), 36, (40, 40, 220, 235), -1)
    cv2.circle(img, (50, 50), 36, (180, 180, 255, 255), 3)
    cv2.circle(img, (42, 42), 10, (180, 180, 255, 200), -1)
    return img


def _draw_transistor_to92() -> np.ndarray:
    img = _make_canvas(120, 100)
    # 3 silver pins
    for px in (30, 60, 90):
        cv2.circle(img, (px, 76), 6, (205, 210, 215, 255), -1)
    # Black D-shaped TO-92 body (flat face at bottom)
    cv2.ellipse(img, (60, 52), (38, 32), 0, 180, 360, (32, 32, 36, 245), -1)
    cv2.rectangle(img, (22, 52), (98, 66), (32, 32, 36, 245), -1)
    cv2.line(img, (22, 66), (98, 66), (120, 120, 125, 255), 2)
    cv2.putText(img, "TO-92", (36, 54), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (215, 215, 210, 255), 1, cv2.LINE_AA)
    return img


def _draw_capacitor_ceramic() -> np.ndarray:
    img = _make_canvas(110, 80)
    # Orange/amber ceramic disc top view
    cv2.ellipse(img, (55, 40), (42, 22), 0, 0, 360, (40, 145, 240, 245), -1)
    cv2.ellipse(img, (55, 40), (42, 22), 0, 0, 360, (25, 95, 175, 255), 2)
    cv2.putText(img, "104", (40, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (30, 30, 30, 255), 1, cv2.LINE_AA)
    return img


def ensure_default_sprites() -> Path:
    """Generate default flat-design PNG sprites in app/assets/components/ if not present."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    generators = {
        "opamp_dip8.png": _draw_opamp_dip8,
        "resistor.png": _draw_resistor,
        "capacitor_poly.png": _draw_capacitor_poly,
        "capacitor_elec.png": _draw_capacitor_elec,
        "trimpot.png": _draw_trimpot,
        "terminal_blue.png": _draw_terminal_block,
        "diode.png": _draw_diode,
        "led.png": _draw_led,
        "transistor_to92.png": _draw_transistor_to92,
        "capacitor_ceramic.png": _draw_capacitor_ceramic,
    }
    for filename, fn in generators.items():
        path = ASSETS_DIR / filename
        if not path.exists():
            cv2.imwrite(str(path), fn())
    return ASSETS_DIR


class SpriteLibrary:
    """Loads component PNG sprites with per-circuit override support."""

    def __init__(self) -> None:
        ensure_default_sprites()
        self._cache: dict[str, np.ndarray] = {}

    def _load_png(self, path: Path) -> np.ndarray | None:
        key = str(path)
        if key in self._cache:
            return self._cache[key]
        if not path.exists():
            return None
        img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if img is None:
            return None
        if img.ndim == 3 and img.shape[2] == 3:
            alpha = np.full((img.shape[0], img.shape[1], 1), 255, dtype=np.uint8)
            img = np.concatenate([img, alpha], axis=2)
        self._cache[key] = img
        return img

    def get_sprite(
        self,
        comp_type: str,
        value: str = "",
        ref_id: str = "",
        circuit_folder: Path | None = None,
    ) -> np.ndarray | None:
        # 1. Check per-circuit custom override (e.g. circuito 2/assets/U1.png)
        if circuit_folder is not None and ref_id:
            custom = circuit_folder / "assets" / f"{ref_id}.png"
            img = self._load_png(custom)
            if img is not None:
                return img

        # 2. Match standard sprite by component type & value
        t = comp_type.lower()
        v = value.lower()
        if "dip" in t or "opamp" in t or "socket" in t:
            name = "opamp_dip8.png"
        elif "resistor" in t:
            name = "resistor.png"
        elif "led" in t:
            name = "led.png"
        elif "diode" in t or "diodo" in t:
            name = "diode.png"
        elif "transistor" in t or "fet" in t or "bjt" in t:
            name = "transistor_to92.png"
        elif "capacitor" in t:
            if "uf" in v or "µf" in v:
                name = "capacitor_elec.png"
            elif "pf" in v or "cer" in t:
                name = "capacitor_ceramic.png"
            else:
                name = "capacitor_poly.png"
        elif "trimpot" in t or "trim" in t:
            name = "trimpot.png"
        else:
            name = "terminal_blue.png"

        return self._load_png(ASSETS_DIR / name)
