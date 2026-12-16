"""Interactive 6x28 perfboard SVG renderer synced with FRENTE/REVERSO, active step, net highlight, and QA."""

from __future__ import annotations

from typing import Literal

from core.circuit_model import CircuitModel, ROW_LABELS
from core.vision_pipeline import QAVisualAlert


def render_board_svg(
    circuit: CircuitModel,
    current_step_idx: int,
    side: Literal["FRENTE", "REVERSO"],
    highlighted_net: str | None = None,
    qa_alerts: list[QAVisualAlert] | None = None,
) -> str:
    """Return an inline SVG string of the 2x8cm (6x28) perfboard with clickable pads."""
    cols = circuit.spec.board.cols
    rows = circuit.spec.board.rows
    flip_x = side == "REVERSO"

    pitch = 26
    pad_r = 6.5
    margin_x = 46
    margin_y = 32
    width = margin_x * 2 + (cols - 1) * pitch
    height = margin_y * 2 + (rows - 1) * pitch

    def cx(col: int) -> float:
        idx = (cols - col) if flip_x else (col - 1)
        return margin_x + idx * pitch

    def cy(row: str) -> float:
        idx = ROW_LABELS.index(row.upper()) if row.upper() in ROW_LABELS else 0
        return margin_y + idx * pitch

    active_pads: set[tuple[int, str]] = set()
    completed_pads: set[tuple[int, str]] = set()
    for i, step in enumerate(circuit.steps):
        if i == current_step_idx:
            active_pads.update(step.pads)
        elif step.completed:
            completed_pads.update(step.pads)

    net_pads: set[tuple[int, str]] = set()
    if highlighted_net and highlighted_net in circuit.net_to_pads:
        net_pads.update(circuit.net_to_pads[highlighted_net])

    alert_pads: dict[tuple[int, str], str] = {}
    if qa_alerts:
        for alert in qa_alerts:
            color = "#DC2626" if alert.severity == "critical" else "#CA8A04"
            for p in alert.pads:
                alert_pads[p] = color

    board_bg = "#1D4D33" if side == "FRENTE" else "#163B27"
    parts: list[str] = [
        f'<svg viewBox="0 0 {width} {height}" '
        f'xmlns="http://www.w3.org/2000/svg" style="width:100%; height:auto; display:block; user-select:none;">',
        f'<rect x="4" y="4" width="{width - 8}" height="{height - 8}" rx="8" '
        f'fill="{board_bg}" stroke="#0F2A1B" stroke-width="2"/>',
        # Side indicator watermark
        f'<text x="{width - 14}" y="18" text-anchor="end" font-family="JetBrains Mono, monospace" '
        f'font-size="10" font-weight="700" fill="#A7F3D0" opacity="0.85">{side}</text>',
    ]

    # 4 edge pads on left and right
    for side_x in (18, width - 18):
        for r_i in range(4):
            ey = margin_y + (r_i + 0.5) * ((rows - 1) * pitch / 4.0)
            parts.append(
                f'<circle cx="{side_x:.1f}" cy="{ey:.1f}" r="5.5" fill="#D4AF37" stroke="#8C6D1F" stroke-width="1"/>'
            )

    # Column labels (top)
    for col in range(1, cols + 1):
        x = cx(col)
        parts.append(
            f'<text x="{x:.1f}" y="20" text-anchor="middle" font-family="JetBrains Mono, monospace" '
            f'font-size="8.5" fill="#D1FAE5">{col}</text>'
        )

    # Row labels (left)
    for row in ROW_LABELS[:rows]:
        y = cy(row)
        parts.append(
            f'<text x="32" y="{y + 3:.1f}" text-anchor="middle" font-family="JetBrains Mono, monospace" '
            f'font-size="9" font-weight="700" fill="#D1FAE5">{row}</text>'
        )

    # Draw rail / jumper lines for active & pending steps
    for i, step in enumerate(circuit.steps):
        if len(step.pads) < 2:
            continue
        is_active = i == current_step_idx
        if step.kind in ("rail", "jumper"):
            stroke = "#FF5500" if is_active else ("#22C55E" if step.completed else "#9CA3AF")
            sw = 3.5 if is_active else 1.8
            opacity = "0.95" if is_active else ("0.55" if step.completed else "0.4")
            pts = " ".join(f"{cx(c):.1f},{cy(r):.1f}" for c, r in step.pads)
            parts.append(
                f'<polyline points="{pts}" fill="none" stroke="{stroke}" '
                f'stroke-width="{sw}" stroke-linecap="round" opacity="{opacity}"/>'
            )
        elif is_active:
            xs = [cx(c) for c, _ in step.pads]
            ys = [cy(r) for _, r in step.pads]
            parts.append(
                f'<rect x="{min(xs) - 10:.1f}" y="{min(ys) - 10:.1f}" '
                f'width="{max(xs) - min(xs) + 20:.1f}" height="{max(ys) - min(ys) + 20:.1f}" '
                f'rx="4" fill="#FF5500" fill-opacity="0.16" stroke="#FF5500" stroke-width="2"/>'
            )

    # Draw 6x28 pads
    for row in ROW_LABELS[:rows]:
        for col in range(1, cols + 1):
            key = (col, row)
            x, y = cx(col), cy(row)
            net = circuit.pad_to_net.get(key, "NC")
            info = circuit.pad_to_info.get(key)

            fill = "#C5A059" if side == "REVERSO" else "#E5E7EB"
            stroke = "#785E2B"
            sw = 1.2

            if key in completed_pads:
                fill = "#16A34A"
                stroke = "#DCFCE7"
                sw = 1.6
            if key in active_pads:
                fill = "#FF5500"
                stroke = "#FFFFFF"
                sw = 2.0
            if key in net_pads:
                stroke = "#38BDF8"
                sw = 2.6

            title_txt = f"{row}{col} | Net: {net}"
            if info:
                title_txt += f" | {info.owner_id}.{info.pin_name}"

            # Clickable pad emits custom event handled by NiceGUI
            parts.append(
                f'<g style="cursor:pointer;" onclick="window.cpSelectPad && window.cpSelectPad({col}, \'{row}\', \'{net}\')">'
                f'<title>{title_txt}</title>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{pad_r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#111827"/>'
                f'</g>'
            )

            if key in alert_pads:
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{pad_r + 3.5}" fill="none" '
                    f'stroke="{alert_pads[key]}" stroke-width="2.2"/>'
                )

    parts.append("</svg>")
    return "".join(parts)
