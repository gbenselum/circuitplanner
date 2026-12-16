"""OpenCV resistor detector and IEC 60062 4/5-band color code decoder."""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field

import cv2
import numpy as np


@dataclass
class ResistorDetection:
    ohms: float
    formatted_value: str
    tolerance: str
    bands: list[str]
    box_points: np.ndarray  # (4, 2) int32 polygon in camera frame
    confidence: float = 0.0
    matched_refs: list[str] = field(default_factory=list)


BAND_DIGITS: dict[str, int] = {
    "Negro": 0,
    "Marrón": 1,
    "Rojo": 2,
    "Naranja": 3,
    "Amarillo": 4,
    "Verde": 5,
    "Azul": 6,
    "Violeta": 7,
    "Gris": 8,
    "Blanco": 9,
}

BAND_MULTIPLIERS: dict[str, float] = {
    "Negro": 1.0,
    "Marrón": 10.0,
    "Rojo": 100.0,
    "Naranja": 1_000.0,
    "Amarillo": 10_000.0,
    "Verde": 100_000.0,
    "Azul": 1_000_000.0,
    "Violeta": 10_000_000.0,
    "Dorado": 0.1,
    "Plateado": 0.01,
}

BAND_TOLERANCES: dict[str, str] = {
    "Marrón": "±1%",
    "Rojo": "±2%",
    "Verde": "±0.5%",
    "Azul": "±0.25%",
    "Violeta": "±0.1%",
    "Dorado": "±5%",
    "Plateado": "±10%",
}


def format_ohms(ohms: float) -> str:
    if ohms >= 1_000_000:
        val = ohms / 1_000_000
        return f"{val:g} MΩ"
    if ohms >= 1_000:
        val = ohms / 1_000
        return f"{val:g} kΩ"
    return f"{ohms:g} Ω"


def parse_ohms_string(text: str) -> float | None:
    """Parse strings like '100k', '4.7k', '4k7', '1M', '470' into ohms."""
    s = text.strip().lower().replace("ω", "").replace("ohm", "").replace(" ", "")
    if not s:
        return None
    try:
        if "m" in s:
            parts = s.split("m")
            if len(parts) == 2 and parts[1]:
                return float(f"{parts[0]}.{parts[1]}") * 1_000_000
            return float(parts[0]) * 1_000_000
        if "k" in s:
            parts = s.split("k")
            if len(parts) == 2 and parts[1]:
                return float(f"{parts[0]}.{parts[1]}") * 1_000
            return float(parts[0]) * 1_000
        return float(s)
    except ValueError:
        return None


def classify_band_hsv(h: float, s: float, v: float) -> str:
    """Classify a single band's median HSV (OpenCV scale: H 0..179, S 0..255, V 0..255)."""
    if v < 52:
        return "Negro"
    if s < 42:
        if v > 195:
            return "Blanco"
        if v > 125:
            return "Plateado"
        return "Gris"

    if h < 7 or h >= 170:
        return "Rojo" if v > 85 else "Marrón"
    if 7 <= h < 18:
        if v < 145:
            return "Marrón"
        return "Naranja"
    if 18 <= h < 34:
        return "Dorado" if (s < 160 and v < 195) else "Amarillo"
    if 34 <= h < 82:
        return "Verde"
    if 82 <= h < 126:
        return "Azul"
    if 126 <= h < 170:
        return "Violeta"
    return "Marrón"


def decode_bands(bands: list[str]) -> tuple[float, str, list[str]] | None:
    """Decode 4-band or 5-band color list into (ohms, tolerance, ordered_bands)."""
    if len(bands) < 3 or len(bands) > 5:
        return None

    ordered = list(bands)
    # If tolerance band (gold/silver) is on the left, flip orientation
    if ordered[0] in ("Dorado", "Plateado") and ordered[-1] not in ("Dorado", "Plateado"):
        ordered.reverse()

    if len(ordered) == 3:
        d1 = BAND_DIGITS.get(ordered[0])
        d2 = BAND_DIGITS.get(ordered[1])
        mult = BAND_MULTIPLIERS.get(ordered[2])
        if d1 is None or d2 is None or mult is None:
            return None
        return (d1 * 10 + d2) * mult, "±20%", ordered

    if len(ordered) == 4:
        d1 = BAND_DIGITS.get(ordered[0])
        d2 = BAND_DIGITS.get(ordered[1])
        mult = BAND_MULTIPLIERS.get(ordered[2])
        tol = BAND_TOLERANCES.get(ordered[3], "±5%")
        if d1 is None or d2 is None or mult is None:
            return None
        return (d1 * 10 + d2) * mult, tol, ordered

    # 5-band
    d1 = BAND_DIGITS.get(ordered[0])
    d2 = BAND_DIGITS.get(ordered[1])
    d3 = BAND_DIGITS.get(ordered[2])
    mult = BAND_MULTIPLIERS.get(ordered[3])
    tol = BAND_TOLERANCES.get(ordered[4], "±1%")
    if d1 is None or d2 is None or d3 is None or mult is None:
        return None
    return (d1 * 100 + d2 * 10 + d3) * mult, tol, ordered


class ResistorDetector:
    """Detects axial resistors in a camera frame and decodes their color code."""

    def __init__(self, history_size: int = 5) -> None:
        self._history: deque[str] = deque(maxlen=history_size)
        self.last_detection: ResistorDetection | None = None

    def detect(
        self,
        frame: np.ndarray,
        expected_resistors: list[tuple[str, str]] | None = None,
    ) -> ResistorDetection | None:
        """Scan frame for a beige or blue axial resistor body and decode its bands."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Mask 1: classic beige/tan carbon-film body
        beige_mask = cv2.inRange(hsv, np.array([10, 35, 95]), np.array([28, 165, 245]))
        # Mask 2: light-blue metal-film body
        blue_mask = cv2.inRange(hsv, np.array([92, 55, 85]), np.array([115, 220, 245]))
        mask = cv2.bitwise_or(beige_mask, blue_mask)

        # Bridge dark color bands across the resistor body
        close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        open_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, close_kernel, iterations=2)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, open_kernel, iterations=1)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        fh, fw = frame.shape[:2]
        min_area = max(900, int(fh * fw * 0.0012))
        max_area = int(fh * fw * 0.12)

        best_det: ResistorDetection | None = None
        best_area = 0.0

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area or area > max_area:
                continue
            rect = cv2.minAreaRect(cnt)
            (cx, cy), (rw, rh), angle = rect
            long_side = max(rw, rh)
            short_side = min(rw, rh)
            if short_side < 14:
                continue
            aspect = long_side / short_side
            if not (1.6 <= aspect <= 5.8):
                continue

            crop = self._extract_horizontal_crop(frame, rect)
            if crop is None or crop.shape[1] < 40 or crop.shape[0] < 12:
                continue

            bands = self._read_bands_from_crop(crop)
            decoded = decode_bands(bands)
            if decoded is None:
                continue

            ohms, tol, ordered = decoded
            if ohms <= 0 or ohms > 100_000_000:
                continue

            if area > best_area:
                best_area = area
                box = cv2.boxPoints(rect).astype(np.int32)
                matched = self._match_bom(ohms, expected_resistors)
                best_det = ResistorDetection(
                    ohms=ohms,
                    formatted_value=f"{format_ohms(ohms)} {tol}",
                    tolerance=tol,
                    bands=ordered,
                    box_points=box,
                    confidence=min(1.0, area / 6000.0),
                    matched_refs=matched,
                )

        if best_det is not None:
            self._history.append(best_det.formatted_value)
            # Stabilize readout with majority vote over recent frames
            common_val, count = Counter(self._history).most_common(1)[0]
            if count >= 2 or len(self._history) == 1:
                self.last_detection = best_det
        else:
            self._history.clear()
            self.last_detection = None

        return self.last_detection

    def _extract_horizontal_crop(self, frame: np.ndarray, rect) -> np.ndarray | None:
        (cx, cy), (rw, rh), angle = rect
        if rw < rh:
            rw, rh = rh, rw
            angle += 90.0
        M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
        rotated = cv2.warpAffine(frame, M, (frame.shape[1], frame.shape[0]), flags=cv2.INTER_LINEAR)
        x0 = max(0, int(cx - rw / 2))
        y0 = max(0, int(cy - rh / 2))
        x1 = min(frame.shape[1], int(cx + rw / 2))
        y1 = min(frame.shape[0], int(cy + rh / 2))
        if x1 <= x0 or y1 <= y0:
            return None
        return rotated[y0:y1, x0:x1]

    def _read_bands_from_crop(self, crop: np.ndarray) -> list[str]:
        h, w = crop.shape[:2]
        # Sample central horizontal band (avoid top/bottom specular highlight edges)
        y0, y1 = int(h * 0.28), max(int(h * 0.72), int(h * 0.28) + 2)
        x0, x1 = int(w * 0.08), int(w * 0.92)
        strip = crop[y0:y1, x0:x1]
        if strip.size == 0:
            return []

        strip_lab = cv2.cvtColor(strip, cv2.COLOR_BGR2LAB).astype(np.float32)
        strip_hsv = cv2.cvtColor(strip, cv2.COLOR_BGR2HSV).astype(np.float32)

        # Estimate resistor body color as the median LAB across the strip
        col_lab = np.median(strip_lab, axis=0)  # (W, 3)
        body_lab = np.median(col_lab, axis=0)   # (3,)

        # Color distance from body background (median is ~0 on body)
        dist = np.linalg.norm(col_lab - body_lab, axis=1)
        thresh = max(14.0, float(np.median(dist)) + 14.0)
        is_band = dist > thresh

        # Extract contiguous band segments
        segments: list[tuple[int, int]] = []
        in_seg = False
        start = 0
        min_w = max(2, int(strip.shape[1] * 0.025))
        for x, flag in enumerate(is_band):
            if flag and not in_seg:
                in_seg = True
                start = x
            elif not flag and in_seg:
                in_seg = False
                if (x - start) >= min_w:
                    segments.append((start, x))
        if in_seg and (len(is_band) - start) >= min_w:
            segments.append((start, len(is_band)))

        # Keep up to 5 strongest bands if noisy
        if len(segments) > 5:
            segments = sorted(segments, key=lambda s: float(np.mean(dist[s[0]:s[1]])), reverse=True)[:5]
            segments.sort(key=lambda s: s[0])

        bands: list[str] = []
        for s0, s1 in segments:
            patch_hsv = strip_hsv[:, s0:s1, :]
            mh = float(np.median(patch_hsv[:, :, 0]))
            ms = float(np.median(patch_hsv[:, :, 1]))
            mv = float(np.median(patch_hsv[:, :, 2]))
            bands.append(classify_band_hsv(mh, ms, mv))

        return bands

    def _match_bom(
        self,
        ohms: float,
        expected_resistors: list[tuple[str, str]] | None,
    ) -> list[str]:
        if not expected_resistors:
            return []
        matches: list[str] = []
        for ref_id, val_str in expected_resistors:
            target = parse_ohms_string(val_str)
            if target and abs(target - ohms) / max(target, 1.0) <= 0.12:
                matches.append(f"{ref_id} ({val_str})")
        return matches
