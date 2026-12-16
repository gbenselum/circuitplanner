"""Multi-component visual detector: resistors, diodes, transistors, capacitors, electrolytics & unrecognized logger."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import cv2
import numpy as np

from core.component_catalog import get_devices_by_category
from core.resistor_detector import ResistorDetection, ResistorDetector

UNRECOGNIZED_DIR = Path(__file__).resolve().parents[1] / "logs" / "unrecognized"

ComponentCategory = Literal[
    "resistor",
    "diode",
    "transistor",
    "capacitor",
    "electrolytic",
    "unrecognized",
]


@dataclass
class ComponentDetection:
    category: ComponentCategory
    label: str
    detail: str
    box_points: np.ndarray  # (4, 2) int32
    confidence: float = 0.0
    matched_refs: list[str] = field(default_factory=list)
    catalog_examples: list[str] = field(default_factory=list)
    resistor_data: ResistorDetection | None = None
    log_path: str | None = None


class ComponentDetector:
    """Detects resistors, diodes, transistors, capacitors, electrolytics, and logs unrecognized parts."""

    def __init__(self, log_cooldown_s: float = 5.0) -> None:
        self.resistor_detector = ResistorDetector()
        self.log_cooldown_s = log_cooldown_s
        self._last_log_t: float = 0.0
        self.last_detection: ComponentDetection | None = None
        self.unrecognized_count: int = self._count_existing_logs()

    def _count_existing_logs(self) -> int:
        if not UNRECOGNIZED_DIR.exists():
            return 0
        return len(list(UNRECOGNIZED_DIR.glob("*.json")))

    def detect(
        self,
        frame: np.ndarray,
        expected_resistors: list[tuple[str, str]] | None = None,
        board_corners: np.ndarray | None = None,
    ) -> ComponentDetection | None:
        # 1. Priority: Resistor color-code detector
        r_det = self.resistor_detector.detect(frame, expected_resistors=expected_resistors)
        if r_det is not None:
            det = ComponentDetection(
                category="resistor",
                label=f"RESISTOR: {r_det.formatted_value}",
                detail=" · ".join(r_det.bands),
                box_points=r_det.box_points,
                confidence=r_det.confidence,
                matched_refs=r_det.matched_refs,
                resistor_data=r_det,
            )
            self.last_detection = det
            return det

        # Build ROI mask excluding the calibrated green board (so we inspect loose parts)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        ignore_mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        if board_corners is not None:
            cv2.fillPoly(ignore_mask, [board_corners.astype(np.int32)], 255)

        # 2. Electrolytic capacitor (dark cylinder + bright metallic top or white/silver stripe)
        det = self._detect_electrolytic(frame, hsv, ignore_mask)
        if det is not None:
            self.last_detection = det
            return det

        # 3. Diode (DO-41 black cylinder with silver/white cathode band, or DO-35 orange glass)
        det = self._detect_diode(frame, hsv, ignore_mask)
        if det is not None:
            self.last_detection = det
            return det

        # 4. Film / Ceramic capacitor (yellow/red box or orange disc)
        det = self._detect_capacitor(frame, hsv, ignore_mask)
        if det is not None:
            self.last_detection = det
            return det

        # 5. Transistor (TO-92 compact black body or TO-220)
        det = self._detect_transistor(frame, hsv, ignore_mask)
        if det is not None:
            self.last_detection = det
            return det

        # 6. Unrecognized object check (prominent non-background contour)
        det = self._detect_unrecognized(frame, hsv, ignore_mask)
        self.last_detection = det
        return det

    def _detect_electrolytic(
        self, frame: np.ndarray, hsv: np.ndarray, ignore_mask: np.ndarray
    ) -> ComponentDetection | None:
        # Dark blue/black body
        dark_mask = cv2.inRange(hsv, np.array([90, 25, 15]), np.array([140, 220, 110]))
        dark_mask = cv2.bitwise_and(dark_mask, cv2.bitwise_not(ignore_mask))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_CLOSE, k, iterations=2)

        cnts, _ = cv2.findContours(dark_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        fh, fw = frame.shape[:2]
        min_area = max(900, int(fh * fw * 0.0012))
        for cnt in sorted(cnts, key=cv2.contourArea, reverse=True)[:3]:
            area = cv2.contourArea(cnt)
            if area < min_area or area > fh * fw * 0.08:
                continue
            perim = cv2.arcLength(cnt, True)
            if perim <= 0:
                continue
            circularity = 4 * np.pi * area / (perim * perim)
            if circularity < 0.62:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            roi_hsv = hsv[y:y + h, x:x + w]
            # Check for bright aluminum top or white/silver negative stripe
            bright_ratio = float(np.mean((roi_hsv[:, :, 2] > 165) & (roi_hsv[:, :, 1] < 65)))
            if bright_ratio > 0.08:
                box = np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], dtype=np.int32)
                examples = [d.part_number for d in get_devices_by_category("electrolytic")[:4]]
                return ComponentDetection(
                    category="electrolytic",
                    label="CAP. ELECTROLÍTICO",
                    detail="Cilindro con banda negativa / tapa aluminio",
                    box_points=box,
                    confidence=min(1.0, circularity),
                    catalog_examples=examples,
                )
        return None

    def _detect_diode(
        self, frame: np.ndarray, hsv: np.ndarray, ignore_mask: np.ndarray
    ) -> ComponentDetection | None:
        # DO-41 black body
        black_mask = cv2.inRange(hsv, np.array([0, 0, 10]), np.array([179, 90, 75]))
        black_mask = cv2.bitwise_and(black_mask, cv2.bitwise_not(ignore_mask))
        k = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
        black_mask = cv2.morphologyEx(black_mask, cv2.MORPH_CLOSE, k, iterations=2)

        cnts, _ = cv2.findContours(black_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        fh, fw = frame.shape[:2]
        min_area = max(700, int(fh * fw * 0.0009))
        for cnt in sorted(cnts, key=cv2.contourArea, reverse=True)[:3]:
            area = cv2.contourArea(cnt)
            if area < min_area or area > fh * fw * 0.05:
                continue
            rect = cv2.minAreaRect(cnt)
            (_, _), (rw, rh), _ = rect
            long_s, short_s = max(rw, rh), min(rw, rh)
            if short_s < 10:
                continue
            aspect = long_s / short_s
            if not (1.8 <= aspect <= 4.8):
                continue
            box = cv2.boxPoints(rect).astype(np.int32)
            x, y, w, h = cv2.boundingRect(cnt)
            roi_hsv = hsv[y:y + h, x:x + w]
            # Look for silver/white cathode band
            silver_ratio = float(np.mean((roi_hsv[:, :, 2] > 155) & (roi_hsv[:, :, 1] < 55)))
            if silver_ratio > 0.05:
                examples = [d.part_number for d in get_devices_by_category("diode")[:4]]
                return ComponentDetection(
                    category="diode",
                    label="DIODO (DO-41 / 1N400x)",
                    detail="Cuerpo negro + banda cátodo plateada",
                    box_points=box,
                    confidence=0.78,
                    catalog_examples=examples,
                )
        return None

    def _detect_capacitor(
        self, frame: np.ndarray, hsv: np.ndarray, ignore_mask: np.ndarray
    ) -> ComponentDetection | None:
        # Yellow/amber film box or orange ceramic disc
        cap_mask = cv2.inRange(hsv, np.array([15, 110, 120]), np.array([34, 255, 255]))
        cap_mask = cv2.bitwise_and(cap_mask, cv2.bitwise_not(ignore_mask))
        k = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
        cap_mask = cv2.morphologyEx(cap_mask, cv2.MORPH_CLOSE, k, iterations=2)

        cnts, _ = cv2.findContours(cap_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        fh, fw = frame.shape[:2]
        min_area = max(700, int(fh * fw * 0.0009))
        for cnt in sorted(cnts, key=cv2.contourArea, reverse=True)[:3]:
            area = cv2.contourArea(cnt)
            if area < min_area or area > fh * fw * 0.06:
                continue
            rect = cv2.minAreaRect(cnt)
            (_, _), (rw, rh), _ = rect
            long_s, short_s = max(rw, rh), min(rw, rh)
            if short_s < 12:
                continue
            aspect = long_s / short_s
            if 0.8 <= aspect <= 2.2:
                box = cv2.boxPoints(rect).astype(np.int32)
                examples = [d.part_number for d in get_devices_by_category("capacitor")[:4]]
                return ComponentDetection(
                    category="capacitor",
                    label="CAPACITOR (Film / Cerámico)",
                    detail="Cuerpo amarillo/naranja no polarizado",
                    box_points=box,
                    confidence=0.72,
                    catalog_examples=examples,
                )
        return None

    def _detect_transistor(
        self, frame: np.ndarray, hsv: np.ndarray, ignore_mask: np.ndarray
    ) -> ComponentDetection | None:
        # Compact black TO-92 / TO-220 body
        black_mask = cv2.inRange(hsv, np.array([0, 0, 10]), np.array([179, 85, 70]))
        black_mask = cv2.bitwise_and(black_mask, cv2.bitwise_not(ignore_mask))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        black_mask = cv2.morphologyEx(black_mask, cv2.MORPH_CLOSE, k, iterations=2)

        cnts, _ = cv2.findContours(black_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        fh, fw = frame.shape[:2]
        min_area = max(700, int(fh * fw * 0.0009))
        for cnt in sorted(cnts, key=cv2.contourArea, reverse=True)[:3]:
            area = cv2.contourArea(cnt)
            if area < min_area or area > fh * fw * 0.05:
                continue
            rect = cv2.minAreaRect(cnt)
            (_, _), (rw, rh), _ = rect
            long_s, short_s = max(rw, rh), min(rw, rh)
            if short_s < 12:
                continue
            aspect = long_s / short_s
            if 0.8 <= aspect <= 1.75:
                box = cv2.boxPoints(rect).astype(np.int32)
                examples = [d.part_number for d in get_devices_by_category("transistor")[:4]]
                return ComponentDetection(
                    category="transistor",
                    label="TRANSISTOR (TO-92 / TO-220)",
                    detail="Encapsulado negro 3 pines",
                    box_points=box,
                    confidence=0.68,
                    catalog_examples=examples,
                )
        return None

    def _detect_unrecognized(
        self, frame: np.ndarray, hsv: np.ndarray, ignore_mask: np.ndarray
    ) -> ComponentDetection | None:
        """Detect a prominent saturated/contrasting object outside the board that wasn't classified."""
        sat_mask = cv2.inRange(hsv, np.array([0, 95, 50]), np.array([179, 255, 255]))
        sat_mask = cv2.bitwise_and(sat_mask, cv2.bitwise_not(ignore_mask))
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        sat_mask = cv2.morphologyEx(sat_mask, cv2.MORPH_CLOSE, k, iterations=2)

        cnts, _ = cv2.findContours(sat_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return None
        fh, fw = frame.shape[:2]
        cnt = max(cnts, key=cv2.contourArea)
        area = cv2.contourArea(cnt)
        if area < max(1400, int(fh * fw * 0.002)) or area > fh * fw * 0.15:
            return None

        rect = cv2.minAreaRect(cnt)
        box = cv2.boxPoints(rect).astype(np.int32)
        x, y, w, h = cv2.boundingRect(cnt)
        log_path = self.log_unrecognized(frame, (x, y, w, h), area, hsv[y:y + h, x:x + w])
        return ComponentDetection(
            category="unrecognized",
            label="UNRECOGNIZED",
            detail="Dispositivo no reconocido (log guardado)",
            box_points=box,
            confidence=0.0,
            log_path=log_path,
        )

    def log_unrecognized(
        self,
        frame: np.ndarray,
        bbox: tuple[int, int, int, int],
        area: float,
        roi_hsv: np.ndarray,
    ) -> str | None:
        """Save crop PNG + JSON metadata to app/logs/unrecognized/ with cooldown."""
        now = time.monotonic()
        if (now - self._last_log_t) < self.log_cooldown_s:
            return None
        self._last_log_t = now

        UNRECOGNIZED_DIR.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        stem = f"unrec_{ts}_{int(now * 100) % 1000}"
        x, y, w, h = bbox
        crop = frame[max(0, y - 8):min(frame.shape[0], y + h + 8), max(0, x - 8):min(frame.shape[1], x + w + 8)]
        img_path = UNRECOGNIZED_DIR / f"{stem}.png"
        json_path = UNRECOGNIZED_DIR / f"{stem}.json"

        if crop.size > 0:
            cv2.imwrite(str(img_path), crop)

        meta = {
            "timestamp": ts,
            "bbox": {"x": int(x), "y": int(y), "w": int(w), "h": int(h)},
            "area_px": float(area),
            "aspect_ratio": round(max(w, h) / max(min(w, h), 1), 2),
            "median_hsv": [
                round(float(np.median(roi_hsv[:, :, 0])), 1),
                round(float(np.median(roi_hsv[:, :, 1])), 1),
                round(float(np.median(roi_hsv[:, :, 2])), 1),
            ] if roi_hsv.size else [0, 0, 0],
            "image_file": img_path.name,
            "status": "pending_review",
        }
        json_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        self.unrecognized_count += 1
        return str(json_path)
