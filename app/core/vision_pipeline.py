"""OpenCV vision pipeline: UVC capture, green board auto-detect, 4-point homography, ROI 6x28, Mock AR."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import cv2
import numpy as np

from core.circuit_model import BuildStep, CircuitModel, ROW_LABELS, ROW_TO_IDX
from core.component_detector import ComponentDetection
from core.component_sprites import SpriteLibrary

CALIBRATION_FILE = Path(__file__).resolve().parents[1] / "calibration.json"

# Canonical rectified board dimensions (2x8 cm perfboard: 28 cols x 6 rows + edge margins)
RECT_W = 1120
RECT_H = 280
MARGIN_X = 56   # ~1.4 cols margin on each side for edge pads
MARGIN_Y = 20   # top/bottom margin


@dataclass
class PadObservation:
    col: int
    row: str
    diff_score: float = 0.0
    metallic_score: float = 0.0
    state: Literal["VACIO", "COMPONENTE", "SOLDADO", "PUENTE"] = "VACIO"


@dataclass
class QAVisualAlert:
    kind: Literal["short", "wrong_pad", "unsoldered", "off_by_one"]
    pads: list[tuple[int, str]]
    message: str
    severity: Literal["critical", "warning"] = "critical"


def order_corners(pts: np.ndarray) -> np.ndarray:
    """Order 4 points as [top-left, top-right, bottom-right, bottom-left]."""
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).reshape(-1)
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    return np.array([tl, tr, br, bl], dtype=np.float32)


def auto_detect_green_board(frame: np.ndarray) -> np.ndarray | None:
    """Detect the green 2x8 cm perfboard in HSV space and return 4 ordered corners."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # Green perfboard range (excludes gray aluminum S<35 and light-blue silicone mat H>88)
    lower_green = np.array([32, 35, 25], dtype=np.uint8)
    upper_green = np.array([88, 255, 255], dtype=np.uint8)
    mask = cv2.inRange(hsv, lower_green, upper_green)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    h, w = frame.shape[:2]
    min_area = (h * w) * 0.02
    best_contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(best_contour) < min_area:
        return None

    rect = cv2.minAreaRect(best_contour)
    box = cv2.boxPoints(rect)
    return order_corners(box)


def pad_to_rect_xy(col: int, row: str, cols: int = 28, rows: int = 6, flip_x: bool = False) -> tuple[float, float]:
    """Map (col 1..28, row A..F) to rectified pixel coordinates."""
    r_idx = ROW_TO_IDX.get(row.upper(), 0)
    c_idx = (cols - col) if flip_x else (col - 1)
    usable_w = RECT_W - 2 * MARGIN_X
    usable_h = RECT_H - 2 * MARGIN_Y
    x = MARGIN_X + (c_idx + 0.5) * (usable_w / cols)
    y = MARGIN_Y + (r_idx + 0.5) * (usable_h / rows)
    return x, y


class VisionPipeline:
    """Thread-safe webcam capture, homography calibration, ROI analysis, and Mock AR renderer."""

    def __init__(self, camera_index: int = 0) -> None:
        self.camera_index = camera_index
        self._cap: cv2.VideoCapture | None = None
        self._lock = threading.Lock()
        self._running = False
        self._thread: threading.Thread | None = None

        self.latest_frame: np.ndarray | None = None
        self.latest_rectified: np.ndarray | None = None
        self.baseline_rectified: np.ndarray | None = None
        self.fps: float = 0.0
        self.camera_ok: bool = False

        # 4 corners in camera frame coordinates: TL, TR, BR, BL
        self.corners: np.ndarray | None = None
        self.sprites = SpriteLibrary()
        self._load_calibration()

    def start(self) -> bool:
        if self._running:
            return self.camera_ok
        self._cap = cv2.VideoCapture(self.camera_index, cv2.CAP_V4L2)
        if not self._cap.isOpened():
            self._cap = cv2.VideoCapture(self.camera_index)
        if self._cap.isOpened():
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self._cap.set(cv2.CAP_PROP_FPS, 30)
            self.camera_ok = True
        else:
            self.camera_ok = False

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        return self.camera_ok

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        if self._cap:
            self._cap.release()
            self._cap = None
        self.camera_ok = False

    def _capture_loop(self) -> None:
        last_t = time.perf_counter()
        while self._running:
            if self._cap and self._cap.isOpened():
                ok, frame = self._cap.read()
                if ok and frame is not None:
                    now = time.perf_counter()
                    dt = max(now - last_t, 1e-3)
                    self.fps = 0.85 * self.fps + 0.15 * (1.0 / dt)
                    last_t = now
                    with self._lock:
                        self.latest_frame = frame
                        self.camera_ok = True
                else:
                    time.sleep(0.05)
            else:
                time.sleep(0.2)

    def get_frame(self) -> np.ndarray | None:
        with self._lock:
            return None if self.latest_frame is None else self.latest_frame.copy()

    def set_corners(self, pts: list[tuple[float, float]] | np.ndarray, save: bool = True) -> None:
        ordered = order_corners(np.asarray(pts, dtype=np.float32))
        with self._lock:
            self.corners = ordered
        if save:
            self._save_calibration()

    def auto_calibrate(self) -> tuple[bool, str]:
        frame = self.get_frame()
        if frame is None:
            return False, "Sin señal de webcam."
        detected = auto_detect_green_board(frame)
        if detected is None:
            return False, "No se detectó placa verde. Ajustá iluminación o usá calibración manual de 4 esquinas."
        self.set_corners(detected, save=True)
        return True, "Placa verde detectada automáticamente. Podés ajustar las 4 esquinas si hace falta."

    def capture_baseline(self, side: Literal["FRENTE", "REVERSO"] = "FRENTE") -> bool:
        frame = self.get_frame()
        if frame is None or self.corners is None:
            return False
        rect = self.rectify(frame, flip_x=(side == "REVERSO"))
        if rect is None:
            return False
        with self._lock:
            self.baseline_rectified = rect.copy()
        return True

    def _get_homography(self, flip_x: bool = False) -> tuple[np.ndarray | None, np.ndarray | None]:
        if self.corners is None:
            return None, None
        dst = np.array(
            [[0, 0], [RECT_W - 1, 0], [RECT_W - 1, RECT_H - 1], [0, RECT_H - 1]],
            dtype=np.float32,
        )
        if flip_x:
            dst = np.array(
                [[RECT_W - 1, 0], [0, 0], [0, RECT_H - 1], [RECT_W - 1, RECT_H - 1]],
                dtype=np.float32,
            )
        H = cv2.getPerspectiveTransform(self.corners, dst)
        H_inv = cv2.getPerspectiveTransform(dst, self.corners)
        return H, H_inv

    def rectify(self, frame: np.ndarray, flip_x: bool = False) -> np.ndarray | None:
        H, _ = self._get_homography(flip_x=flip_x)
        if H is None:
            return None
        rect = cv2.warpPerspective(frame, H, (RECT_W, RECT_H))
        with self._lock:
            self.latest_rectified = rect
        return rect

    def analyze_pads(
        self,
        rectified: np.ndarray,
        cols: int = 28,
        rows: int = 6,
    ) -> tuple[dict[tuple[int, str], PadObservation], dict[tuple[tuple[int, str], tuple[int, str]], float]]:
        """Sample 6x28 pad ROIs and adjacent bridge regions."""
        hsv = cv2.cvtColor(rectified, cv2.COLOR_BGR2HSV)
        base = self.baseline_rectified
        obs: dict[tuple[int, str], PadObservation] = {}
        bridges: dict[tuple[tuple[int, str], tuple[int, str]], float] = {}

        radius = 10
        for r_idx, r_label in enumerate(ROW_LABELS[:rows]):
            for col in range(1, cols + 1):
                cx, cy = pad_to_rect_xy(col, r_label, cols=cols, rows=rows, flip_x=False)
                x0, x1 = max(0, int(cx - radius)), min(RECT_W, int(cx + radius))
                y0, y1 = max(0, int(cy - radius)), min(RECT_H, int(cy + radius))

                roi_hsv = hsv[y0:y1, x0:x1]
                # Metallic/solder heuristic: low saturation, high value
                sat = float(np.mean(roi_hsv[:, :, 1])) if roi_hsv.size else 255.0
                val = float(np.mean(roi_hsv[:, :, 2])) if roi_hsv.size else 0.0
                metallic = max(0.0, (val - 135.0) / 120.0) * max(0.0, (95.0 - sat) / 95.0)

                diff = 0.0
                if base is not None and base.shape == rectified.shape:
                    roi_cur = rectified[y0:y1, x0:x1].astype(np.float32)
                    roi_bas = base[y0:y1, x0:x1].astype(np.float32)
                    diff = float(np.mean(np.abs(roi_cur - roi_bas))) / 255.0

                if metallic > 0.32:
                    state: Literal["VACIO", "COMPONENTE", "SOLDADO", "PUENTE"] = "SOLDADO"
                elif diff > 0.14:
                    state = "COMPONENTE"
                else:
                    state = "VACIO"

                obs[(col, r_label)] = PadObservation(
                    col=col,
                    row=r_label,
                    diff_score=diff,
                    metallic_score=metallic,
                    state=state,
                )

        # Sample horizontal & vertical midpoints between adjacent pads for solder bridges
        for r_idx, r_label in enumerate(ROW_LABELS[:rows]):
            for col in range(1, cols + 1):
                cx, cy = pad_to_rect_xy(col, r_label, cols=cols, rows=rows, flip_x=False)
                # Right neighbor
                if col < cols:
                    nx, ny = pad_to_rect_xy(col + 1, r_label, cols=cols, rows=rows, flip_x=False)
                    mx, my = int((cx + nx) / 2), int((cy + ny) / 2)
                    patch = hsv[max(0, my - 5):min(RECT_H, my + 5), max(0, mx - 5):min(RECT_W, mx + 5)]
                    if patch.size:
                        sat = float(np.mean(patch[:, :, 1]))
                        val = float(np.mean(patch[:, :, 2]))
                        score = max(0.0, (val - 150.0) / 105.0) * max(0.0, (80.0 - sat) / 80.0)
                        bridges[((col, r_label), (col + 1, r_label))] = score
                # Down neighbor
                if r_idx + 1 < rows:
                    next_r = ROW_LABELS[r_idx + 1]
                    nx, ny = pad_to_rect_xy(col, next_r, cols=cols, rows=rows, flip_x=False)
                    mx, my = int((cx + nx) / 2), int((cy + ny) / 2)
                    patch = hsv[max(0, my - 5):min(RECT_H, my + 5), max(0, mx - 5):min(RECT_W, mx + 5)]
                    if patch.size:
                        sat = float(np.mean(patch[:, :, 1]))
                        val = float(np.mean(patch[:, :, 2]))
                        score = max(0.0, (val - 150.0) / 105.0) * max(0.0, (80.0 - sat) / 80.0)
                        bridges[((col, r_label), (col, next_r))] = score

        return obs, bridges

    def _paste_bgra(self, canvas: np.ndarray, sprite: np.ndarray, x0: int, y0: int, w: int, h: int) -> None:
        if w <= 2 or h <= 2:
            return
        resized = cv2.resize(sprite, (w, h), interpolation=cv2.INTER_AREA)
        ch, cw = canvas.shape[:2]
        cx0, cy0 = max(0, x0), max(0, y0)
        cx1, cy1 = min(cw, x0 + w), min(ch, y0 + h)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        sx0, sy0 = cx0 - x0, cy0 - y0
        sx1, sy1 = sx0 + (cx1 - cx0), sy0 + (cy1 - cy0)
        patch = resized[sy0:sy1, sx0:sx1]
        alpha = patch[:, :, 3:4].astype(np.float32) / 255.0
        dst = canvas[cy0:cy1, cx0:cx1]
        dst_a = dst[:, :, 3:4].astype(np.float32) / 255.0
        out_a = alpha + dst_a * (1.0 - alpha)
        safe_a = np.maximum(out_a, 1e-5)
        dst[:, :, :3] = (
            (patch[:, :, :3].astype(np.float32) * alpha + dst[:, :, :3].astype(np.float32) * dst_a * (1.0 - alpha))
            / safe_a
        ).astype(np.uint8)
        dst[:, :, 3:4] = (out_a * 255.0).astype(np.uint8)

    def _build_mockup_canvas(self, circuit: CircuitModel) -> np.ndarray:
        """Render all circuit components & terminals as flat PNG sprites on a rectified BGRA canvas."""
        canvas = np.zeros((RECT_H, RECT_W, 4), dtype=np.uint8)
        cols = circuit.spec.board.cols
        rows = circuit.spec.board.rows
        pitch_x = (RECT_W - 2 * MARGIN_X) / cols
        pitch_y = (RECT_H - 2 * MARGIN_Y) / rows

        # 1. Terminals (tile terminal_blue.png per pin)
        for term in circuit.spec.terminals:
            sprite = self.sprites.get_sprite(term.type, term.value or "", term.id, circuit.folder)
            if sprite is None or not term.pins:
                continue
            pts = [pad_to_rect_xy(p.col, (p.row or term.row or "A").upper(), cols=cols, rows=rows, flip_x=False) for p in term.pins]
            for px, py in pts:
                w = int(pitch_x * 0.96)
                h = int(pitch_y * 0.96)
                self._paste_bgra(canvas, sprite, int(px - w / 2), int(py - h / 2), w, h)
            # Label terminal
            cx = int(sum(p[0] for p in pts) / len(pts))
            cy = int(sum(p[1] for p in pts) / len(pts))
            cv2.putText(canvas, term.id, (cx - 16, max(16, cy - 16)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255, 255), 1, cv2.LINE_AA)

        # 2. Board components
        for comp in circuit.spec.board_components:
            sprite = self.sprites.get_sprite(comp.type, comp.value, comp.id, circuit.folder)
            if sprite is None or not comp.pins:
                continue
            pts = [pad_to_rect_xy(p.col, (p.row or "A").upper(), cols=cols, rows=rows, flip_x=False) for p in comp.pins]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            dx = max_x - min_x
            dy = max_y - min_y

            spr = sprite
            if dy > dx * 1.2 and ("resistor" in comp.type.lower() or "capacitor" in comp.type.lower()):
                spr = cv2.rotate(sprite, cv2.ROTATE_90_CLOCKWISE)

            w = max(int(dx + pitch_x * 0.85), int(pitch_x * 0.95))
            h = max(int(dy + pitch_y * 0.85), int(pitch_y * 0.95))
            x0 = int((min_x + max_x) / 2 - w / 2)
            y0 = int((min_y + max_y) / 2 - h / 2)
            self._paste_bgra(canvas, spr, x0, y0, w, h)
            cv2.putText(canvas, comp.id, (x0 + 4, max(16, y0 + 14)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255, 255), 1, cv2.LINE_AA)

        return canvas

    def render_annotated_frame(
        self,
        frame: np.ndarray,
        circuit: CircuitModel,
        current_step_idx: int,
        side: Literal["FRENTE", "REVERSO"],
        mock_ar: bool,
        mockup_components: bool = False,
        highlighted_net: str | None = None,
        qa_alerts: list[QAVisualAlert] | None = None,
        calibrating_points: list[tuple[float, float]] | None = None,
        component_detection: ComponentDetection | None = None,
    ) -> np.ndarray:
        """Render live frame with calibration corners, optional Mock AR pending overlay, and QA alerts."""
        out = frame.copy()

        # Draw in-progress manual calibration points
        if calibrating_points:
            for i, (px, py) in enumerate(calibrating_points):
                cv2.circle(out, (int(px), int(py)), 8, (0, 85, 255), -1)
                cv2.putText(out, f"P{i+1}", (int(px) + 10, int(py) - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 85, 255), 2)

        # Component / Unrecognized detection overlay (works even before board calibration)

        # Component / Unrecognized detection overlay (works even before board calibration)
        if component_detection is not None:
            box = component_detection.box_points.reshape((-1, 1, 2))
            color = (68, 68, 239) if component_detection.category == "unrecognized" else (255, 200, 0)
            cv2.polylines(out, [box], True, color, 2, cv2.LINE_AA)
            bx = int(np.min(component_detection.box_points[:, 0]))
            by = max(28, int(np.min(component_detection.box_points[:, 1])) - 10)
            label = component_detection.label
            if component_detection.matched_refs:
                label += f"  [{component_detection.matched_refs[0]}]"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 2)
            cv2.rectangle(out, (bx - 4, by - th - 6), (bx + tw + 8, by + 4), (22, 22, 22), -1)
            cv2.putText(out, label, (bx + 2, by), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2, cv2.LINE_AA)

        # Component / Unrecognized detection overlay (works even before board calibration)
        if component_detection is not None:
            box = component_detection.box_points.reshape((-1, 1, 2))
            color = (68, 68, 239) if component_detection.category == "unrecognized" else (255, 200, 0)
            cv2.polylines(out, [box], True, color, 2, cv2.LINE_AA)
            bx = int(np.min(component_detection.box_points[:, 0]))
            by = max(28, int(np.min(component_detection.box_points[:, 1])) - 10)
            label = component_detection.label
            if component_detection.matched_refs:
                label += f"  [{component_detection.matched_refs[0]}]"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 2)
            cv2.rectangle(out, (bx - 4, by - th - 6), (bx + tw + 8, by + 4), (22, 22, 22), -1)
            cv2.putText(out, label, (bx + 2, by), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2, cv2.LINE_AA)

        if self.corners is None:
            cv2.putText(
                out,
                "SIN CALIBRAR — Pulsa AUTO-DETECTAR o CALIBRAR 4 ESQUINAS",
                (24, 42),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 85, 255),
                2,
                cv2.LINE_AA,
            )
            return out

        _, H_inv = self._get_homography(flip_x=(side == "REVERSO"))
        if H_inv is None:
            return out

        def rect_to_cam(rx: float, ry: float) -> tuple[int, int]:
            pt = np.array([[[rx, ry]]], dtype=np.float32)
            mapped = cv2.perspectiveTransform(pt, H_inv)[0][0]
            return int(mapped[0]), int(mapped[1])

        # Subtle board outline
        poly = self.corners.astype(np.int32).reshape((-1, 1, 2))
        cv2.polylines(out, [poly], True, (210, 210, 210), 1, cv2.LINE_AA)

        # Component PNG Mockup Layer (perspective-warped onto live board)
        if mockup_components:
            mockup_rgba = self._build_mockup_canvas(circuit)
            warped = cv2.warpPerspective(
                mockup_rgba,
                H_inv,
                (out.shape[1], out.shape[0]),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0, 0),
            )
            alpha = (warped[:, :, 3:4].astype(np.float32) / 255.0) * 0.88
            out = (warped[:, :, :3].astype(np.float32) * alpha + out.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)

        overlay = out.copy()
        cols = circuit.spec.board.cols
        rows = circuit.spec.board.rows

        # Mock AR: ONLY pending (not completed) items
        if mock_ar:
            # Subtle 6x28 grid dots
            for r_label in ROW_LABELS[:rows]:
                for col in range(1, cols + 1):
                    rx, ry = pad_to_rect_xy(col, r_label, cols=cols, rows=rows, flip_x=False)
                    cx, cy = rect_to_cam(rx, ry)
                    cv2.circle(overlay, (cx, cy), 2, (160, 160, 160), -1)

            for i, step in enumerate(circuit.steps):
                if step.completed:
                    continue
                is_active = i == current_step_idx
                # BGR colors: Technical Orange (#FF5500 -> BGR 0,85,255) for active, soft gray for remaining
                color = (0, 85, 255) if is_active else (175, 175, 175)
                thickness = 3 if is_active else 1

                cam_pts = []
                for col, row in step.pads:
                    rx, ry = pad_to_rect_xy(col, row, cols=cols, rows=rows, flip_x=False)
                    cam_pts.append(rect_to_cam(rx, ry))

                if step.kind in ("rail", "jumper") and len(cam_pts) >= 2:
                    for p1, p2 in zip(cam_pts, cam_pts[1:]):
                        cv2.line(overlay, p1, p2, color, thickness, cv2.LINE_AA)
                elif len(cam_pts) >= 2:
                    # Component outline connecting its pads
                    xs = [p[0] for p in cam_pts]
                    ys = [p[1] for p in cam_pts]
                    cv2.rectangle(overlay, (min(xs) - 8, min(ys) - 8), (max(xs) + 8, max(ys) + 8), color, thickness, cv2.LINE_AA)

                for pt in cam_pts:
                    cv2.circle(overlay, pt, 7 if is_active else 4, color, -1 if is_active else 1, cv2.LINE_AA)

                if is_active and cam_pts:
                    lx, ly = cam_pts[0]
                    cv2.putText(
                        overlay,
                        f"{step.ref_id}",
                        (lx + 10, max(20, ly - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        color,
                        2,
                        cv2.LINE_AA,
                    )

            cv2.addWeighted(overlay, 0.72, out, 0.28, 0, out)

        # Continuity net highlight (always visible when user clicks a net)
        if highlighted_net and highlighted_net in circuit.net_to_pads:
            net_pts = []
            for col, row in circuit.net_to_pads[highlighted_net]:
                rx, ry = pad_to_rect_xy(col, row, cols=cols, rows=rows, flip_x=False)
                net_pts.append(rect_to_cam(rx, ry))
            for pt in net_pts:
                cv2.circle(out, pt, 9, (255, 200, 0), 2, cv2.LINE_AA)

        # QA Alerts (always visible even when Mock AR is OFF)
        if qa_alerts:
            for alert in qa_alerts:
                color = (30, 30, 235) if alert.severity == "critical" else (0, 200, 245)
                for col, row in alert.pads:
                    rx, ry = pad_to_rect_xy(col, row, cols=cols, rows=rows, flip_x=False)
                    cx, cy = rect_to_cam(rx, ry)
                    cv2.circle(out, (cx, cy), 12, color, 2, cv2.LINE_AA)

        return out

    def _save_calibration(self) -> None:
        # Component / Unrecognized detection overlay (works even before board calibration)

        # Component / Unrecognized detection overlay (works even before board calibration)
        if component_detection is not None:
            box = component_detection.box_points.reshape((-1, 1, 2))
            color = (68, 68, 239) if component_detection.category == "unrecognized" else (255, 200, 0)
            cv2.polylines(out, [box], True, color, 2, cv2.LINE_AA)
            bx = int(np.min(component_detection.box_points[:, 0]))
            by = max(28, int(np.min(component_detection.box_points[:, 1])) - 10)
            label = component_detection.label
            if component_detection.matched_refs:
                label += f"  [{component_detection.matched_refs[0]}]"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 2)
            cv2.rectangle(out, (bx - 4, by - th - 6), (bx + tw + 8, by + 4), (22, 22, 22), -1)
            cv2.putText(out, label, (bx + 2, by), cv2.FONT_HERSHEY_SIMPLEX, 0.58, color, 2, cv2.LINE_AA)

        if self.corners is None:
            return
        data = {"corners": self.corners.tolist()}
        CALIBRATION_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_calibration(self) -> None:
        if not CALIBRATION_FILE.exists():
            return
        try:
            data = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))
            pts = data.get("corners")
            if pts and len(pts) == 4:
                self.corners = order_corners(np.asarray(pts, dtype=np.float32))
        except Exception:
            self.corners = None
