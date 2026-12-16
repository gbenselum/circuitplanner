"""CircuitPlanner Vision — NiceGUI + OpenCV desktop web application."""

from __future__ import annotations

import asyncio
import time
from typing import Literal

import cv2
import numpy as np
from fastapi.responses import StreamingResponse
from nicegui import app, ui

from core.circuit_model import CircuitModel, discover_circuits
from core.component_detector import ComponentDetection, ComponentDetector
from core.qa_engine import QAEngine, QAResult
from core.vision_pipeline import QAVisualAlert, VisionPipeline
from ui.svg_view import render_board_svg
from ui.theme import GLOBAL_CSS


class AppState:
    def __init__(self) -> None:
        self.circuits: list[CircuitModel] = discover_circuits()
        self.circuit_idx: int = 0
        self.current_step_idx: int = 0
        self.side: Literal["FRENTE", "REVERSO"] = "FRENTE"
        self.mock_ar: bool = True
        self.mockup_components: bool = False
        self.resistor_detector_enabled: bool = True
        self.auto_advance: bool = True
        self.highlighted_net: str | None = None
        self.selected_pad_label: str = "—"

        self.calibrating: bool = False
        self.cal_points: list[tuple[float, float]] = []

        self.vision = VisionPipeline(camera_index=0)
        self.qa = QAEngine(stability_seconds=1.5)
        self.component_detector = ComponentDetector()
        self.last_component: ComponentDetection | None = None
        self.last_qa: QAResult = QAResult()
        self.status_message: str = "Listo. Pulsa AUTO-DETECTAR o CALIBRAR 4 ESQ."

    @property
    def circuit(self) -> CircuitModel:
        return self.circuits[self.circuit_idx]

    def select_circuit(self, idx: int) -> None:
        self.circuit_idx = idx
        self.current_step_idx = 0
        self.highlighted_net = None
        self.qa.reset_timer()
        if self.circuit.steps:
            self.side = self.circuit.steps[0].side

    def complete_current_step(self) -> None:
        steps = self.circuit.steps
        if not steps:
            return
        steps[self.current_step_idx].completed = True
        self.qa.reset_timer()
        # Advance to next incomplete step
        for i in range(self.current_step_idx + 1, len(steps)):
            if not steps[i].completed:
                self.current_step_idx = i
                self.side = steps[i].side
                return
        for i in range(0, self.current_step_idx):
            if not steps[i].completed:
                self.current_step_idx = i
                self.side = steps[i].side
                return


state = AppState()


def _make_placeholder_frame(message: str = "Esperando webcam (/dev/video0)...") -> np.ndarray:
    img = np.full((540, 960, 3), 22, dtype=np.uint8)
    cv2.putText(img, "CIRCUITPLANNER VISION", (40, 240), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (240, 240, 236), 2, cv2.LINE_AA)
    cv2.putText(img, message, (40, 285), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 85, 255), 1, cv2.LINE_AA)
    return img


async def mjpeg_generator():
    """Stream annotated OpenCV frames as multipart MJPEG."""
    last_qa_t = 0.0
    last_res_t = 0.0
    while True:
        frame = state.vision.get_frame()
        if frame is None:
            out = _make_placeholder_frame()
        else:
            now = time.monotonic()
            # Run multi-component detector (resistors, diodes, transistors, caps, unrecognized) at ~3 Hz
            if state.resistor_detector_enabled and (now - last_res_t) >= 0.30:
                last_res_t = now
                expected_r = [
                    (c.id, c.value)
                    for c in state.circuit.spec.board_components
                    if "resistor" in c.type.lower()
                ]
                state.last_component = state.component_detector.detect(
                    frame,
                    expected_resistors=expected_r,
                    board_corners=state.vision.corners,
                )
            elif not state.resistor_detector_enabled:
                state.last_component = None

            # Run ROI + QA analysis at ~6 Hz to keep CPU light
            if state.vision.corners is not None and (now - last_qa_t) >= 0.16:
                last_qa_t = now
                rect = state.vision.rectify(frame, flip_x=(state.side == "REVERSO"))
                if rect is not None:
                    obs, bridges = state.vision.analyze_pads(
                        rect,
                        cols=state.circuit.spec.board.cols,
                        rows=state.circuit.spec.board.rows,
                    )
                    qa_res = state.qa.evaluate(
                        circuit=state.circuit,
                        current_step_idx=state.current_step_idx,
                        side=state.side,
                        observations=obs,
                        bridges=bridges,
                        has_baseline=(state.vision.baseline_rectified is not None),
                    )
                    state.last_qa = qa_res
                    if qa_res.auto_advance and state.auto_advance:
                        state.complete_current_step()

            out = state.vision.render_annotated_frame(
                frame=frame,
                circuit=state.circuit,
                current_step_idx=state.current_step_idx,
                side=state.side,
                mock_ar=state.mock_ar,
                mockup_components=state.mockup_components,
                highlighted_net=state.highlighted_net,
                qa_alerts=state.last_qa.alerts,
                calibrating_points=state.cal_points if state.calibrating else None,
                component_detection=state.last_component,
            )

        ok, buf = cv2.imencode(".jpg", out, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
        if ok:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buf.tobytes() + b"\r\n"
            )
        await asyncio.sleep(0.033)


@app.get("/video_feed")
async def video_feed():
    return StreamingResponse(
        mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.on_startup
async def on_startup() -> None:
    state.vision.start()


@app.on_shutdown
async def on_shutdown() -> None:
    state.vision.stop()


@ui.page("/")
def index_page() -> None:
    ui.add_head_html(f"<style>{GLOBAL_CSS}</style>")

    if not state.circuits:
        ui.label("No se encontraron archivos circuito_N.json en el repositorio.").classes("p-8 text-red-600 font-bold")
        return

    # Containers that refresh on state changes
    svg_container: ui.html
    step_card_container: ui.column
    steps_list_container: ui.column
    bom_container: ui.column
    qa_badge: ui.label
    qa_alerts_box: ui.column
    telemetry_label: ui.label
    stability_bar: ui.linear_progress
    net_info_label: ui.label

    def refresh_ui() -> None:
        c = state.circuit
        # Update SVG
        svg_container.set_content(
            render_board_svg(
                circuit=c,
                current_step_idx=state.current_step_idx,
                side=state.side,
                highlighted_net=state.highlighted_net,
                qa_alerts=state.last_qa.alerts,
            )
        )
        # Update active step card
        step_card_container.clear()
        with step_card_container:
            if c.steps:
                s = c.steps[state.current_step_idx]
                done_count = sum(1 for st in c.steps if st.completed)
                with ui.row().classes("w-full items-center justify-between"):
                    ui.label(f"PASO {s.index} / {len(c.steps)}  ·  FASE {s.phase}").classes(
                        "cp-mono text-xs font-semibold text-[#FF5500]"
                    )
                    ui.label(f"{done_count}/{len(c.steps)} COMPLETADOS").classes(
                        "cp-mono text-xs text-[#6B6B65]"
                    )
                ui.label(s.title).classes("text-lg font-bold tracking-tight mt-1")
                ui.label(s.subtitle).classes("cp-mono text-xs text-[#6B6B65]")
                if s.notes:
                    ui.label(s.notes).classes("text-xs text-[#161616] bg-[#EAEAE6] px-2 py-1 rounded mt-2 w-full")
                with ui.row().classes("w-full items-center gap-2 mt-3"):
                    ui.button("COMPLETAR Y AVANZAR [SPACE]", on_click=on_complete_step).props("unelevated dense").classes(
                        "cp-pill-active cp-mono text-xs px-3 py-1"
                    )
                    ui.button("ANTERIOR", on_click=on_prev_step).props("outline dense color=grey-8").classes(
                        "cp-mono text-xs px-2 py-1"
                    )
                    ui.button("SIGUIENTE", on_click=on_next_step).props("outline dense color=grey-8").classes(
                        "cp-mono text-xs px-2 py-1"
                    )

        # Update checklist
        steps_list_container.clear()
        with steps_list_container:
            for idx, st in enumerate(c.steps):
                is_active = idx == state.current_step_idx
                row_cls = "w-full items-center justify-between px-3 py-2 cursor-pointer cp-step-row"
                if is_active:
                    row_cls += " cp-step-active"
                with ui.row().classes(row_cls).on("click", lambda _, i=idx: on_select_step(i)):
                    with ui.row().classes("items-center gap-2"):
                        icon = "check_circle" if st.completed else ("radio_button_checked" if is_active else "radio_button_unchecked")
                        color = "#15803D" if st.completed else ("#FF5500" if is_active else "#9CA3AF")
                        ui.icon(icon, color=color, size="18px")
                        with ui.column().classes("gap-0"):
                            ui.label(f"{st.index:02d}. {st.title}").classes(
                                "text-xs font-semibold" + (" line-through text-[#6B6B65]" if st.completed else "")
                            )
                            ui.label(st.subtitle).classes("cp-mono text-[11px] text-[#6B6B65]")
                    ui.label(st.side).classes("cp-mono text-[10px] px-1.5 py-0.5 rounded bg-[#EAEAE6] text-[#161616]")

        # Update BOM
        bom_container.clear()
        with bom_container:
            trs_ok, trs_msg = c.check_trs_battery_rule()
            ui.label(trs_msg).classes(
                f"cp-mono text-xs px-2 py-1 rounded w-full mb-2 "
                f"{'bg-green-100 text-green-800' if trs_ok else 'bg-red-100 text-red-800'}"
            )
            for item in c.bom:
                with ui.row().classes("w-full items-center justify-between px-2 py-1.5 border-b border-[#D1D1CB]"):
                    with ui.column().classes("gap-0"):
                        ui.label(f"{item.category} — {item.value}").classes("text-xs font-semibold")
                        ui.label(", ".join(item.refs)).classes("cp-mono text-[11px] text-[#6B6B65]")
                    ui.label(f"×{item.qty}").classes("cp-mono text-xs font-bold bg-[#EAEAE6] px-2 py-0.5 rounded")

    def on_select_step(idx: int) -> None:
        state.current_step_idx = idx
        state.side = state.circuit.steps[idx].side
        state.qa.reset_timer()
        side_toggle.value = state.side
        refresh_ui()

    def on_complete_step() -> None:
        state.complete_current_step()
        side_toggle.value = state.side
        refresh_ui()

    def on_prev_step() -> None:
        if state.current_step_idx > 0:
            state.current_step_idx -= 1
            state.side = state.circuit.steps[state.current_step_idx].side
            side_toggle.value = state.side
            refresh_ui()

    def on_next_step() -> None:
        if state.current_step_idx < len(state.circuit.steps) - 1:
            state.current_step_idx += 1
            state.side = state.circuit.steps[state.current_step_idx].side
            side_toggle.value = state.side
            refresh_ui()

    def on_circuit_change(e) -> None:
        state.select_circuit(int(e.value))
        side_toggle.value = state.side
        refresh_ui()

    def on_side_change(e) -> None:
        state.side = e.value
        refresh_ui()

    def on_mock_ar_change(e) -> None:
        state.mock_ar = bool(e.value)

    def on_mockup_comp_change(e) -> None:
        state.mockup_components = bool(e.value)

    def on_resistor_det_change(e) -> None:
        state.resistor_detector_enabled = bool(e.value)

    def on_auto_detect() -> None:
        ok, msg = state.vision.auto_calibrate()
        state.calibrating = False
        state.cal_points.clear()
        state.status_message = msg
        ui.notify(msg, type="positive" if ok else "warning")

    def on_toggle_manual_cal() -> None:
        state.calibrating = not state.calibrating
        state.cal_points.clear()
        if state.calibrating:
            state.status_message = "MODO CALIBRACIÓN: Hacé click en las 4 esquinas de la placa verde (TL, TR, BR, BL)."
            ui.notify("Click en las 4 esquinas de la placa en el video.", type="info")
        else:
            state.status_message = "Calibración manual cancelada."

    def on_capture_baseline() -> None:
        ok = state.vision.capture_baseline(side=state.side)
        if ok:
            state.status_message = f"Frame base capturado ({state.side}). Tracker automático activo."
            ui.notify("Frame base capturado.", type="positive")
        else:
            ui.notify("Calibrá las 4 esquinas antes de capturar el frame base.", type="warning")

    def on_video_click(e) -> None:
        if not state.calibrating:
            return
        x, y = float(e.image_x), float(e.image_y)
        state.cal_points.append((x, y))
        if len(state.cal_points) == 4:
            state.vision.set_corners(state.cal_points, save=True)
            state.calibrating = False
            state.cal_points.clear()
            state.status_message = "Calibración manual guardada (4 esquinas)."
            ui.notify("Calibración 4 esquinas guardada.", type="positive")
        else:
            state.status_message = f"Esquina {len(state.cal_points)}/4 registrada. Click en la siguiente."

    # JS bridge for clicking pads inside inline SVG
    def handle_pad_click(e) -> None:
        args = e.args or {}
        col = args.get("col")
        row = args.get("row")
        net = args.get("net", "NC")
        if state.highlighted_net == net and net != "NC":
            state.highlighted_net = None
            state.selected_pad_label = "—"
        else:
            state.highlighted_net = None if net == "NC" else net
            state.selected_pad_label = f"{row}{col} → NET: {net}"
        net_info_label.set_text(state.selected_pad_label)
        refresh_ui()

    ui.on("cp_pad_click", handle_pad_click)
    ui.add_body_html(
        """
        <script>
          window.cpSelectPad = function(col, row, net) {
            emitEvent('cp_pad_click', {col: col, row: row, net: net});
          };
        </script>
        """
    )

    # Keyboard shortcuts
    def handle_key(e) -> None:
        if e.action.keydown:
            if e.key.name in (" ", "Enter"):
                on_complete_step()
            elif e.key.name.lower() == "m":
                mock_switch.value = not mock_switch.value
            elif e.key.name.lower() == "c":
                mockup_comp_switch.value = not mockup_comp_switch.value
            elif e.key.name.lower() == "f":
                side_toggle.value = "REVERSO" if state.side == "FRENTE" else "FRENTE"

    ui.keyboard(on_key=handle_key)

    # ── TOP BAR (Dieter Rams / Teenage Engineering) ──────────────────────────
    with ui.row().classes("w-full cp-topbar px-4 py-2 items-center justify-between gap-3 flex-wrap"):
        with ui.row().classes("items-center gap-3"):
            ui.label("CIRCUITPLANNER").classes("cp-mono text-sm font-bold tracking-widest")
            ui.label("VISION").classes("cp-mono text-[10px] px-1.5 py-0.5 rounded bg-[#FF5500] text-white font-bold")

            options = {i: f"{c.short_name} — {c.spec.name[:34]}" for i, c in enumerate(state.circuits)}
            ui.select(options=options, value=0, on_change=on_circuit_change).props("dense outlined").classes(
                "w-64 bg-white text-xs"
            )

        with ui.row().classes("items-center gap-2 flex-wrap"):
            side_toggle = ui.toggle(
                {"FRENTE": "FRENTE", "REVERSO": "REVERSO"},
                value=state.side,
                on_change=on_side_change,
            ).props("dense unelevated toggle-color=deep-orange-7 color=grey-3 text-color=grey-9").classes("cp-mono text-xs")

            mock_switch = ui.switch("MOCK AR", value=state.mock_ar, on_change=on_mock_ar_change).props(
                "dense color=deep-orange-7"
            ).classes("cp-mono text-xs font-semibold")

            mockup_comp_switch = ui.switch("MOCKUP COMP", value=state.mockup_components, on_change=on_mockup_comp_change).props(
                "dense color=deep-orange-7"
            ).classes("cp-mono text-xs font-semibold")

            ui.switch("DETECTOR COMP", value=state.resistor_detector_enabled, on_change=on_resistor_det_change).props(
                "dense color=deep-orange-7"
            ).classes("cp-mono text-xs font-semibold")

            ui.button("AUTO-DETECTAR", on_click=on_auto_detect).props("outline dense color=grey-9").classes("cp-mono text-xs")
            ui.button("CAL 4 ESQ", on_click=on_toggle_manual_cal).props("outline dense color=grey-9").classes("cp-mono text-xs")
            ui.button("BASE VACÍA", on_click=on_capture_baseline).props("outline dense color=grey-9").classes("cp-mono text-xs")

            qa_badge = ui.label("QA: OK").classes(
                "cp-mono text-xs font-bold px-2.5 py-1 rounded bg-[#15803D] text-white"
            )

    # ── MAIN SPLIT-SCREEN ────────────────────────────────────────────────────
    with ui.row().classes("w-full p-3 gap-3 items-start no-wrap").style("height: calc(100vh - 58px);"):
        # LEFT PANEL: Live Webcam + Mock AR + QA Telemetry
        with ui.column().classes("w-7/12 h-full gap-2"):
            with ui.element("div").classes("cp-bezel w-full overflow-hidden relative flex-grow flex items-center justify-center"):
                ui.interactive_image(
                    source="/video_feed",
                    on_mouse=on_video_click,
                    events=["mousedown"],
                ).classes("w-full h-full object-contain")

            with ui.column().classes("cp-card w-full p-2.5 gap-1.5"):
                with ui.row().classes("w-full items-center justify-between"):
                    telemetry_label = ui.label(state.status_message).classes("cp-mono text-xs text-[#161616]")
                    ui.switch("AUTO-AVANCE", value=True, on_change=lambda e: setattr(state, "auto_advance", bool(e.value))).props(
                        "dense color=deep-orange-7"
                    ).classes("cp-mono text-[11px]")
                stability_bar = ui.linear_progress(value=0.0, show_value=False).props("color=deep-orange-7 track-color=grey-3")
                resistor_readout = ui.label("DETECTOR: — (acercá R, diodo, transistor o capacitor)").classes(
                    "cp-mono text-xs px-2 py-1 rounded bg-[#EAEAE6] text-[#6B6B65] w-full"
                )
                qa_alerts_box = ui.column().classes("w-full gap-1")

        # RIGHT PANEL: Synchronized SVG + Active Step + Checklist / BOM
        with ui.column().classes("w-5/12 h-full gap-2 overflow-hidden"):
            # SVG Board View
            with ui.column().classes("cp-card w-full p-2 gap-1"):
                with ui.row().classes("w-full items-center justify-between"):
                    ui.label("PLACA 2×8 CM (6×28) — CLICK EN PAD PARA CONTINUIDAD").classes(
                        "cp-mono text-[10px] font-semibold text-[#6B6B65]"
                    )
                    net_info_label = ui.label("—").classes("cp-mono text-[11px] font-bold text-[#0284C7]")
                svg_container = ui.html("", sanitize=False).classes("w-full")

            # Active Step Card
            step_card_container = ui.column().classes("cp-card w-full p-3 gap-0")

            # Tabs: PASOS / BOM
            with ui.column().classes("cp-card w-full flex-grow overflow-hidden gap-0"):
                with ui.tabs().props("dense align=left active-color=deep-orange-7 indicator-color=deep-orange-7").classes(
                    "w-full border-b border-[#D1D1CB] cp-mono text-xs"
                ) as tabs:
                    tab_steps = ui.tab("PASOS")
                    tab_bom = ui.tab("BOM")
                with ui.tab_panels(tabs, value=tab_steps).classes("w-full flex-grow overflow-y-auto p-0 bg-transparent"):
                    with ui.tab_panel(tab_steps).classes("p-0"):
                        steps_list_container = ui.column().classes("w-full gap-0")
                    with ui.tab_panel(tab_bom).classes("p-2"):
                        bom_container = ui.column().classes("w-full gap-0")

    # Periodic UI sync for FPS, QA status, and stability progress
    last_step_seen = [-1]

    def sync_telemetry() -> None:
        qa = state.last_qa
        stability_bar.set_value(qa.stability_progress)

        cam_txt = f"{state.vision.fps:.0f} FPS" if state.vision.camera_ok else "SIN CAM"
        cal_txt = "CAL OK" if state.vision.corners is not None else "SIN CAL"
        base_txt = "BASE OK" if state.vision.baseline_rectified is not None else "SIN BASE"
        telemetry_label.set_text(f"[{cam_txt} · {cal_txt} · {base_txt}]  {state.status_message}")

        det = state.last_component
        unrec_n = state.component_detector.unrecognized_count
        if det is not None:
            if det.category == "unrecognized":
                resistor_readout.set_text(f"⚠ UNRECOGNIZED · {det.detail} (Logs guardados: {unrec_n})")
                resistor_readout.classes(
                    replace="cp-mono text-xs font-bold px-2 py-1 rounded bg-[#7F1D1D] text-[#FCA5A5] w-full"
                )
            else:
                extra = f"  ✓ BOM: {', '.join(det.matched_refs)}" if det.matched_refs else (
                    f"  · Ej: {', '.join(det.catalog_examples)}" if det.catalog_examples else ""
                )
                resistor_readout.set_text(f"{det.label}  [{det.detail}]{extra}")
                resistor_readout.classes(
                    replace="cp-mono text-xs font-bold px-2 py-1 rounded bg-[#161616] text-[#FACC15] w-full"
                )
        else:
            resistor_readout.set_text(f"DETECTOR: — (acercá R, diodo, transistor o capacitor · Unrec logs: {unrec_n})")
            resistor_readout.classes(
                replace="cp-mono text-xs px-2 py-1 rounded bg-[#EAEAE6] text-[#6B6B65] w-full"
            )

        if qa.status == "CRITICAL":
            qa_badge.set_text("QA: CORTO / ERROR")
            qa_badge.classes(replace="cp-mono text-xs font-bold px-2.5 py-1 rounded bg-[#DC2626] text-white")
        elif qa.status == "WARN":
            qa_badge.set_text("QA: AVISO")
            qa_badge.classes(replace="cp-mono text-xs font-bold px-2.5 py-1 rounded bg-[#CA8A04] text-white")
        else:
            qa_badge.set_text("QA: OK")
            qa_badge.classes(replace="cp-mono text-xs font-bold px-2.5 py-1 rounded bg-[#15803D] text-white")

        qa_alerts_box.clear()
        with qa_alerts_box:
            for a in qa.alerts[:3]:
                bg = "bg-red-100 text-red-800 border-red-300" if a.severity == "critical" else "bg-amber-100 text-amber-900 border-amber-300"
                ui.label(f"⚠ {a.message}").classes(f"cp-mono text-[11px] px-2 py-1 rounded border w-full {bg}")

        if last_step_seen[0] != state.current_step_idx:
            last_step_seen[0] = state.current_step_idx
            side_toggle.value = state.side
            refresh_ui()

    ui.timer(0.25, sync_telemetry)
    refresh_ui()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="CircuitPlanner Vision",
        host="127.0.0.1",
        port=8080,
        reload=False,
        show=False,
    )
