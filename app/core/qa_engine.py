"""Automatic step progress tracker and Early QA engine (shorts, wrong pads, unsoldered, off-by-one)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Literal

from core.circuit_model import CircuitModel
from core.vision_pipeline import PadObservation, QAVisualAlert


@dataclass
class QAResult:
    auto_advance: bool = False
    stability_progress: float = 0.0  # 0.0 .. 1.0
    alerts: list[QAVisualAlert] = field(default_factory=list)
    status: Literal["OK", "WARN", "CRITICAL"] = "OK"


class QAEngine:
    """Tracks step completion stability (~1.5s) and runs Early QA checks against the circuit netlist."""

    def __init__(self, stability_seconds: float = 1.5) -> None:
        self.stability_seconds = stability_seconds
        self._stable_since: float | None = None
        self._tracked_step_idx: int = -1

    def reset_timer(self) -> None:
        self._stable_since = None

    def evaluate(
        self,
        circuit: CircuitModel,
        current_step_idx: int,
        side: Literal["FRENTE", "REVERSO"],
        observations: dict[tuple[int, str], PadObservation],
        bridges: dict[tuple[tuple[int, str], tuple[int, str]], float],
        has_baseline: bool,
    ) -> QAResult:
        result = QAResult()
        if not observations or current_step_idx < 0 or current_step_idx >= len(circuit.steps):
            return result

        if self._tracked_step_idx != current_step_idx:
            self._tracked_step_idx = current_step_idx
            self._stable_since = None

        step = circuit.steps[current_step_idx]
        now = time.monotonic()

        # 1. Check active step completion stability (requires baseline for reliable diff)
        if has_baseline and not step.completed and step.pads:
            active_hits = 0
            for pad in step.pads:
                obs = observations.get(pad)
                if not obs:
                    continue
                if side == "REVERSO":
                    if obs.metallic_score > 0.28 or obs.diff_score > 0.16:
                        active_hits += 1
                else:
                    if obs.diff_score > 0.14 or obs.state != "VACIO":
                        active_hits += 1

            ratio = active_hits / max(len(step.pads), 1)
            if ratio >= 0.7:
                if self._stable_since is None:
                    self._stable_since = now
                elapsed = now - self._stable_since
                result.stability_progress = min(1.0, elapsed / self.stability_seconds)
                if elapsed >= self.stability_seconds:
                    result.auto_advance = True
                    self._stable_since = None
            else:
                self._stable_since = None
                result.stability_progress = 0.0

        # 2. Short-circuit detection between adjacent pads of different nets
        for (pad_a, pad_b), score in bridges.items():
            if score < 0.45:
                continue
            net_a = circuit.pad_to_net.get(pad_a, "NC")
            net_b = circuit.pad_to_net.get(pad_b, "NC")
            if net_a != "NC" and net_b != "NC" and net_a != net_b:
                result.alerts.append(
                    QAVisualAlert(
                        kind="short",
                        pads=[pad_a, pad_b],
                        message=f"Corto detectado entre {net_a} ({pad_a[1]}{pad_a[0]}) y {net_b} ({pad_b[1]}{pad_b[0]})",
                        severity="critical",
                    )
                )

        # 3. Wrong-pad & off-by-one detection (only when baseline is captured)
        if has_baseline:
            allowed_pads: set[tuple[int, str]] = set()
            for i, s in enumerate(circuit.steps):
                if s.completed or i == current_step_idx:
                    allowed_pads.update(s.pads)

            shifted_left = {(c - 1, r) for c, r in step.pads if c > 1}
            shifted_right = {(c + 1, r) for c, r in step.pads if c < circuit.spec.board.cols}

            wrong_pads: list[tuple[int, str]] = []
            for pad, obs in observations.items():
                if pad in allowed_pads:
                    continue
                if obs.diff_score > 0.24:
                    wrong_pads.append(pad)

            if wrong_pads:
                wp_set = set(wrong_pads)
                if step.pads and (wp_set & shifted_left or wp_set & shifted_right):
                    sample = list(wp_set & (shifted_left | shifted_right))[:4]
                    coords = ", ".join(f"{r}{c}" for c, r in sample)
                    result.alerts.append(
                        QAVisualAlert(
                            kind="off_by_one",
                            pads=sample,
                            message=f"Posible desplazamiento ±1 columna en {coords} (esperado {step.ref_id})",
                            severity="critical",
                        )
                    )
                else:
                    sample = wrong_pads[:4]
                    coords = ", ".join(f"{r}{c}" for c, r in sample)
                    result.alerts.append(
                        QAVisualAlert(
                            kind="wrong_pad",
                            pads=sample,
                            message=f"Actividad en pad fuera de paso: {coords}",
                            severity="warning",
                        )
                    )

        # 4. Unsoldered pin check in REVERSO mode for active step
        if side == "REVERSO" and not step.completed and len(step.pads) <= 10:
            unsoldered = [
                p for p in step.pads
                if p in observations and observations[p].metallic_score < 0.22
            ]
            if unsoldered and len(unsoldered) < len(step.pads):
                coords = ", ".join(f"{r}{c}" for c, r in unsoldered[:4])
                result.alerts.append(
                    QAVisualAlert(
                        kind="unsoldered",
                        pads=unsoldered[:4],
                        message=f"Pin sin soldar en {step.ref_id}: {coords}",
                        severity="warning",
                    )
                )

        if any(a.severity == "critical" for a in result.alerts):
            result.status = "CRITICAL"
        elif result.alerts:
            result.status = "WARN"
        else:
            result.status = "OK"

        return result
