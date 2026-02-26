"""
Hospital Emergency Room Simulation — Desktop Application
=========================================================
Main entry-point.  Uses a QStackedWidget for three screens:
  0 = Setup   – parameters only (floor plan & graphs hidden)
  1 = Running – animated floor plan + live stats + graphs
  2 = Results – final statistics summary

Launch:
    python main.py
"""

import sys
import os

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QLabel, QPushButton, QSpinBox, QDoubleSpinBox,
    QSlider, QGroupBox, QFormLayout, QFrame, QSplitter,
    QMessageBox, QStatusBar, QSizePolicy, QScrollArea, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QFont, QColor, QPalette

# Local modules
from animation_canvas import AnimationCanvas
from graphs_panel import GraphsPanel
from simulation_engine import SimulationController


# ═══════════════════════════════════════════════════════
# STYLESHEET
# ═══════════════════════════════════════════════════════

ARENA_STYLE = """
QMainWindow {
    background-color: #F9FAFB;
}

QGroupBox {
    background-color: #FFFFFF;
    border: 2px solid #E5E7EB;
    border-radius: 10px;
    margin-top: 18px;
    padding: 22px 16px 16px 16px;
    font-weight: bold;
    color: #374151;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    color: #1F2937;
}

QSpinBox, QDoubleSpinBox {
    border: 2px solid #D1D5DB;
    border-radius: 6px;
    padding: 6px 10px;
    background-color: #FFFFFF;
    min-width: 120px;
    font-size: 13px;
}
QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #3B82F6;
}
QSpinBox:disabled, QDoubleSpinBox:disabled {
    background-color: #F3F4F6;
    color: #9CA3AF;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #E5E7EB;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #3B82F6;
    width: 18px;
    margin: -6px 0;
    border-radius: 9px;
}
QSlider::sub-page:horizontal {
    background: #93C5FD;
    border-radius: 3px;
}

QStatusBar {
    background: #1E293B;
    color: #CBD5E1;
    font-size: 12px;
    padding: 2px 8px;
}
"""


# ═══════════════════════════════════════════════════════
# MAIN WINDOW
# ═══════════════════════════════════════════════════════

class ERSimulationApp(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle(
            "Hospital Emergency Room Simulation  \u2014  Arena-Style")
        self.setGeometry(80, 40, 1500, 900)
        self.setMinimumSize(1100, 700)

        # ── state ─────────────────────────────────────
        self._running = False
        self._paused = False
        self._pending_data: dict = {}
        self._graph_counter = 0
        self._last_stats: dict = {}

        # ── stacked widget (3 screens) ────────────────
        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

        self._build_setup_screen()       # index 0
        self._build_simulation_screen()  # index 1
        self._build_results_screen()     # index 2

        self._stack.setCurrentIndex(0)

        # ── simulation controller ─────────────────────
        self.sim_controller = SimulationController(self._sim_callback)

        # ── GUI-update timer ──────────────────────────
        self._gui_timer = QTimer(self)
        self._gui_timer.timeout.connect(self._process_pending)
        self._gui_timer.start(50)  # 20 Hz

        # ── status bar ────────────────────────────────
        sb = QStatusBar()
        sb.showMessage("  Ready  \u2502  Configure parameters and press "
                       "\u25b6 Run Simulation")
        self.setStatusBar(sb)

    # ══════════════════════════════════════════════════
    # SCREEN 0 — SETUP
    # ══════════════════════════════════════════════════

    def _build_setup_screen(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)

        # Scrollable so it works on smaller screens
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        layout.setSpacing(16)
        layout.setContentsMargins(40, 30, 40, 40)

        # ── title ─────────────────────────────────────
        icon_lbl = QLabel("\U0001f3e5")               # hospital emoji
        icon_lbl.setFont(QFont('Segoe UI Emoji', 42))
        icon_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_lbl)

        title = QLabel("Hospital Emergency Room Simulation")
        title.setFont(QFont('Segoe UI', 26, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #1E3A5F;")
        layout.addWidget(title)

        subtitle = QLabel("Configure the simulation parameters below, "
                          "then press Run.")
        subtitle.setFont(QFont('Segoe UI', 13))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #6B7280; margin-bottom: 10px;")
        layout.addWidget(subtitle)

        # ── parameter cards in a centered container ───
        cards = QWidget()
        cards.setMaximumWidth(860)
        cards_layout = QVBoxLayout(cards)
        cards_layout.setSpacing(12)

        cards_layout.addWidget(self._make_resource_group())
        cards_layout.addWidget(self._make_timing_group())
        cards_layout.addWidget(self._make_advanced_group())

        layout.addWidget(cards, alignment=Qt.AlignHCenter)

        # ── big run button ────────────────────────────
        self._setup_run_btn = QPushButton("\u25b6   Run Simulation")
        self._setup_run_btn.setFont(QFont('Segoe UI', 17, QFont.Bold))
        self._setup_run_btn.setCursor(Qt.PointingHandCursor)
        self._setup_run_btn.setMinimumHeight(58)
        self._setup_run_btn.setFixedWidth(340)
        self._setup_run_btn.setStyleSheet(
            "QPushButton { background-color:#10B981; color:white;"
            " border:none; border-radius:10px; }"
            "QPushButton:hover { background-color:#059669; }"
            "QPushButton:pressed { background-color:#047857; }"
        )
        self._setup_run_btn.clicked.connect(self._on_run)
        layout.addSpacing(8)
        layout.addWidget(self._setup_run_btn, alignment=Qt.AlignHCenter)
        layout.addSpacing(30)

        scroll.setWidget(inner)
        outer.addWidget(scroll)
        self._stack.addWidget(page)   # index 0

    # ── parameter group builders ──────────────────────

    def _make_resource_group(self) -> QGroupBox:
        grp = QGroupBox("\U0001f3e5  Resource Configuration")
        grp.setFont(QFont('Segoe UI', 12, QFont.Bold))
        form = QFormLayout()
        form.setSpacing(14)
        form.setContentsMargins(24, 24, 24, 18)
        form.setLabelAlignment(Qt.AlignRight)

        self.sp_beds = self._spin(5, 20, 10)
        form.addRow(self._form_label("Number of ER Beds:"), self.sp_beds)

        self.sp_doctors = self._spin(1, 5, 2)
        form.addRow(self._form_label("Number of Doctors:"), self.sp_doctors)

        self.sp_nurses = self._spin(2, 8, 4)
        form.addRow(self._form_label("Number of Nurses:"), self.sp_nurses)

        grp.setLayout(form)
        return grp

    def _make_timing_group(self) -> QGroupBox:
        grp = QGroupBox("\u23f1  Timing Configuration")
        grp.setFont(QFont('Segoe UI', 12, QFont.Bold))
        form = QFormLayout()
        form.setSpacing(14)
        form.setContentsMargins(24, 24, 24, 18)
        form.setLabelAlignment(Qt.AlignRight)

        self.sp_arrival = QDoubleSpinBox()
        self.sp_arrival.setRange(2.0, 15.0)
        self.sp_arrival.setValue(6.0)
        self.sp_arrival.setSingleStep(0.5)
        self.sp_arrival.setDecimals(1)
        self.sp_arrival.setSuffix("  min")
        self.sp_arrival.setFont(QFont('Segoe UI', 12))
        self.sp_arrival.setMinimumHeight(34)
        form.addRow(self._form_label("Mean Interarrival Time:"),
                    self.sp_arrival)

        self.sp_duration = self._spin(8, 48, 24)
        self.sp_duration.setSuffix("  hrs")
        form.addRow(self._form_label("Simulation Duration:"),
                    self.sp_duration)

        grp.setLayout(form)
        return grp

    def _make_advanced_group(self) -> QGroupBox:
        grp = QGroupBox("\u2699  Advanced Settings")
        grp.setFont(QFont('Segoe UI', 12, QFont.Bold))
        form = QFormLayout()
        form.setSpacing(14)
        form.setContentsMargins(24, 24, 24, 18)
        form.setLabelAlignment(Qt.AlignRight)

        self.sp_replications = self._spin(1, 50, 1)
        form.addRow(self._form_label("Replications:"),
                    self.sp_replications)

        # speed slider row
        sw = QWidget()
        sl = QHBoxLayout(sw)
        sl.setContentsMargins(0, 0, 0, 0)
        self.setup_speed_slider = QSlider(Qt.Horizontal)
        self.setup_speed_slider.setRange(1, 100)
        self.setup_speed_slider.setValue(10)
        self.setup_speed_slider.setMinimumWidth(220)
        self.setup_speed_lbl = QLabel("10\u00d7")
        self.setup_speed_lbl.setFont(QFont('Consolas', 12, QFont.Bold))
        self.setup_speed_lbl.setMinimumWidth(48)
        self.setup_speed_slider.valueChanged.connect(
            lambda v: self.setup_speed_lbl.setText(f"{v}\u00d7"))
        sl.addWidget(self.setup_speed_slider)
        sl.addWidget(self.setup_speed_lbl)
        form.addRow(self._form_label("Animation Speed:"), sw)

        grp.setLayout(form)
        return grp

    # ── tiny helpers ──────────────────────────────────

    def _spin(self, lo, hi, val) -> QSpinBox:
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        s.setFont(QFont('Segoe UI', 12))
        s.setMinimumHeight(34)
        return s

    def _form_label(self, text) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(QFont('Segoe UI', 12))
        lbl.setStyleSheet("color:#374151;")
        return lbl

    # ══════════════════════════════════════════════════
    # SCREEN 1 — SIMULATION (running)
    # ══════════════════════════════════════════════════

    def _build_simulation_screen(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(8, 6, 8, 6)
        root.setSpacing(6)

        # ── top control bar ───────────────────────────
        bar = QWidget()
        bar.setFixedHeight(52)
        bar.setStyleSheet("background:#FFFFFF; border-radius:8px;")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 4, 12, 4)

        self.sim_pause_btn = self._ctrl_btn(
            "\u23f8  Pause", "#F59E0B", "#D97706")
        self.sim_pause_btn.clicked.connect(self._on_pause)
        bl.addWidget(self.sim_pause_btn)

        self.sim_stop_btn = self._ctrl_btn(
            "\u23f9  Stop", "#EF4444", "#DC2626")
        self.sim_stop_btn.clicked.connect(self._on_stop)
        bl.addWidget(self.sim_stop_btn)

        self.sim_step_btn = self._ctrl_btn(
            "\u23ed  Step", "#8B5CF6", "#7C3AED")
        self.sim_step_btn.clicked.connect(self._on_step)
        bl.addWidget(self.sim_step_btn)

        bl.addStretch()

        # speed slider (live)
        sp_lbl = QLabel("Speed:")
        sp_lbl.setFont(QFont('Segoe UI', 11))
        bl.addWidget(sp_lbl)
        self.sim_speed_slider = QSlider(Qt.Horizontal)
        self.sim_speed_slider.setRange(1, 100)
        self.sim_speed_slider.setValue(10)
        self.sim_speed_slider.setFixedWidth(180)
        self.sim_speed_lbl = QLabel("10\u00d7")
        self.sim_speed_lbl.setFont(QFont('Consolas', 11, QFont.Bold))
        self.sim_speed_lbl.setMinimumWidth(45)
        self.sim_speed_slider.valueChanged.connect(self._on_speed)
        bl.addWidget(self.sim_speed_slider)
        bl.addWidget(self.sim_speed_lbl)

        root.addWidget(bar)

        # ── middle: canvas + live stats sidebar ───────
        mid = QSplitter(Qt.Horizontal)

        # Animation canvas
        self.animation_canvas = AnimationCanvas()
        mid.addWidget(self.animation_canvas)

        # Live stats sidebar
        sidebar = QWidget()
        sidebar.setFixedWidth(260)
        sidebar.setStyleSheet("background:#FFFFFF; border-radius:8px;")
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(14, 14, 14, 14)
        sb_layout.setSpacing(6)

        # -- clock
        clk_grp = QGroupBox("Simulation Clock")
        clk_grp.setFont(QFont('Segoe UI', 10, QFont.Bold))
        cl = QVBoxLayout()
        self.sim_time_label = QLabel("00:00:00 / 24:00:00")
        self.sim_time_label.setFont(QFont('Consolas', 15, QFont.Bold))
        self.sim_time_label.setAlignment(Qt.AlignCenter)
        self.sim_time_label.setStyleSheet(
            "color:#1E40AF; background:#EFF6FF;"
            " border-radius:6px; padding:8px;")
        cl.addWidget(self.sim_time_label)
        clk_grp.setLayout(cl)
        sb_layout.addWidget(clk_grp)

        # -- live stats
        stats_grp = QGroupBox("Current Status")
        stats_grp.setFont(QFont('Segoe UI', 10, QFont.Bold))
        sf = QFormLayout()
        sf.setSpacing(5)

        self.lbl_patients   = self._stat("0")
        self.lbl_triage_q   = self._stat("0")
        self.lbl_bed_q      = self._stat("0")
        self.lbl_beds_occ   = self._stat("0 / 10")
        self.lbl_doc_util   = self._stat("0.0 %")
        self.lbl_avg_wait   = self._stat("0.0 min")
        self.lbl_discharged = self._stat("0")

        sf.addRow("Patients in System:", self.lbl_patients)
        sf.addRow("Triage Queue:",       self.lbl_triage_q)
        sf.addRow("Bed Queue:",          self.lbl_bed_q)
        sf.addRow("Beds Occupied:",      self.lbl_beds_occ)
        sf.addRow("Doctor Util:",        self.lbl_doc_util)
        sf.addRow("Avg Wait Time:",      self.lbl_avg_wait)
        sf.addRow("Discharged:",         self.lbl_discharged)

        stats_grp.setLayout(sf)
        sb_layout.addWidget(stats_grp)
        sb_layout.addStretch()

        mid.addWidget(sidebar)
        mid.setStretchFactor(0, 1)
        mid.setStretchFactor(1, 0)
        mid.setSizes([1200, 260])

        root.addWidget(mid, stretch=1)

        # ── bottom: graphs ────────────────────────────
        self.graphs_panel = GraphsPanel()
        root.addWidget(self.graphs_panel, stretch=0)

        self._stack.addWidget(page)   # index 1

    def _ctrl_btn(self, text, bg, hover) -> QPushButton:
        btn = QPushButton(text)
        btn.setFont(QFont('Segoe UI', 11, QFont.Bold))
        btn.setCursor(Qt.PointingHandCursor)
        btn.setMinimumHeight(38)
        btn.setStyleSheet(
            f"QPushButton {{ background:{bg}; color:white;"
            f" border:none; border-radius:6px; padding:6px 16px; }}"
            f"QPushButton:hover {{ background:{hover}; }}"
        )
        return btn

    def _stat(self, text) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(QFont('Consolas', 10, QFont.Bold))
        lbl.setStyleSheet("color:#1F2937;")
        return lbl

    # ══════════════════════════════════════════════════
    # SCREEN 2 — RESULTS
    # ══════════════════════════════════════════════════

    def _build_results_screen(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(16)

        checkmark = QLabel("\u2705")
        checkmark.setFont(QFont('Segoe UI Emoji', 40))
        checkmark.setAlignment(Qt.AlignCenter)
        layout.addWidget(checkmark)

        title = QLabel("Simulation Complete")
        title.setFont(QFont('Segoe UI', 26, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color:#065F46;")
        layout.addWidget(title)

        # summary card
        self.results_card = QLabel("")
        self.results_card.setFont(QFont('Segoe UI', 13))
        self.results_card.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.results_card.setWordWrap(True)
        self.results_card.setStyleSheet(
            "background:white; border:2px solid #D1FAE5;"
            " border-radius:10px; padding:28px; color:#1F2937;")
        self.results_card.setMaximumWidth(720)
        self.results_card.setMinimumHeight(260)
        layout.addWidget(self.results_card, alignment=Qt.AlignHCenter)

        # graphs snapshot (reuse GraphsPanel)
        self.results_graphs = GraphsPanel()
        layout.addWidget(self.results_graphs)

        # buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(16)

        self.res_new_btn = QPushButton("\u21bb   New Simulation")
        self.res_new_btn.setFont(QFont('Segoe UI', 14, QFont.Bold))
        self.res_new_btn.setCursor(Qt.PointingHandCursor)
        self.res_new_btn.setMinimumHeight(50)
        self.res_new_btn.setFixedWidth(260)
        self.res_new_btn.setStyleSheet(
            "QPushButton { background:#3B82F6; color:white;"
            " border:none; border-radius:8px; }"
            "QPushButton:hover { background:#2563EB; }")
        self.res_new_btn.clicked.connect(self._on_reset)
        btn_row.addWidget(self.res_new_btn)

        layout.addLayout(btn_row)
        layout.addSpacing(20)

        scroll.setWidget(inner)
        outer.addWidget(scroll)
        self._stack.addWidget(page)   # index 2

    # ══════════════════════════════════════════════════
    # HELPERS — get / set params
    # ══════════════════════════════════════════════════

    def _get_params(self) -> dict:
        return {
            'beds':         self.sp_beds.value(),
            'doctors':      self.sp_doctors.value(),
            'nurses':       self.sp_nurses.value(),
            'arrival_rate': self.sp_arrival.value(),
            'duration':     self.sp_duration.value(),
            'replications': self.sp_replications.value(),
        }

    def _set_params_enabled(self, on: bool):
        for w in (self.sp_beds, self.sp_doctors, self.sp_nurses,
                  self.sp_arrival, self.sp_duration, self.sp_replications,
                  self.setup_speed_slider):
            w.setEnabled(on)

    # ══════════════════════════════════════════════════
    # SIM CALLBACK (from background thread)
    # ══════════════════════════════════════════════════

    def _sim_callback(self, data: dict):
        self._pending_data = data

    # ══════════════════════════════════════════════════
    # GUI-THREAD PROCESSING (20 Hz)
    # ══════════════════════════════════════════════════

    @pyqtSlot()
    def _process_pending(self):
        data = self._pending_data
        if not data or self._stack.currentIndex() != 1:
            return

        self._last_stats = data

        # canvas
        self.animation_canvas.update_entities(data)

        # clock
        t = data.get('time', 0)
        dur = data.get('duration', 1440)
        h, m = int(t // 60), int(t % 60)
        s = int((t * 60) % 60)
        th = int(dur // 60)
        self.sim_time_label.setText(
            f"{h:02d}:{m:02d}:{s:02d} / {th:02d}:00:00")

        # stats sidebar
        self.lbl_patients.setText(str(data.get('patients_in_system', 0)))
        self.lbl_triage_q.setText(str(data.get('triage_queue', 0)))
        self.lbl_bed_q.setText(str(data.get('bed_queue', 0)))
        bo = data.get('beds_occupied', 0)
        bt = data.get('beds_total', 10)
        self.lbl_beds_occ.setText(f"{bo} / {bt}")
        self.lbl_doc_util.setText(f"{data.get('doctor_util',0):.1f} %")
        self.lbl_avg_wait.setText(f"{data.get('avg_wait',0):.1f} min")
        self.lbl_discharged.setText(str(data.get('total_discharged', 0)))

        # graphs (throttled ~4 Hz)
        self._graph_counter += 1
        if self._graph_counter % 5 == 0:
            self.graphs_panel.update_from_data(data)

        # status bar
        arr = data.get('total_arrivals', 0)
        dis = data.get('total_discharged', 0)
        self.statusBar().showMessage(
            f"  Running  \u2502  Sim time: {t:.1f} min  \u2502  "
            f"Arrivals: {arr}  \u2502  Discharged: {dis}")

        # finished?
        if data.get('finished'):
            self._on_finished()

    # ══════════════════════════════════════════════════
    # WORKFLOW ACTIONS
    # ══════════════════════════════════════════════════

    def _on_run(self):
        """Setup -> Simulation screen."""
        if self._running and self._paused:
            self.sim_controller.resume()
            self._paused = False
            self.sim_pause_btn.setText("\u23f8  Pause")
            self.statusBar().showMessage("  Running  \u2502  Resumed")
            return
        if self._running:
            return

        params = self._get_params()

        # Disable setup inputs
        self._set_params_enabled(False)

        # Reset sim-screen widgets
        self.animation_canvas.reset()
        self.graphs_panel.reset()

        # Sync speed slider
        speed_val = self.setup_speed_slider.value()
        self.sim_speed_slider.setValue(speed_val)
        self.sim_speed_lbl.setText(f"{speed_val}\u00d7")

        # Switch to screen 1
        self._stack.setCurrentIndex(1)

        # Start simulation
        self._running = True
        self._paused = False
        self._graph_counter = 0
        self.sim_controller.set_speed(speed_val)
        self.sim_controller.start(params)
        self.statusBar().showMessage(
            "  Running  \u2502  Simulation started \u2026")

    def _on_pause(self):
        if not self._running:
            return
        if self._paused:
            self.sim_controller.resume()
            self._paused = False
            self.sim_pause_btn.setText("\u23f8  Pause")
            self.statusBar().showMessage("  Running  \u2502  Resumed")
        else:
            self.sim_controller.pause()
            self._paused = True
            self.sim_pause_btn.setText("\u25b6  Resume")
            self.statusBar().showMessage("  Paused")

    def _on_stop(self):
        self.sim_controller.stop()
        self._running = False
        self._paused = False
        self.sim_pause_btn.setText("\u23f8  Pause")
        self._show_results()

    def _on_step(self):
        if not self._running:
            self._on_run()
        self.sim_controller.resume()
        QTimer.singleShot(120, self._on_pause)

    def _on_speed(self, val: int):
        self.sim_speed_lbl.setText(f"{val}\u00d7")
        self.sim_controller.set_speed(val)

    def _on_reset(self):
        """Results -> Setup screen."""
        self.sim_controller.stop()
        self._running = False
        self._paused = False
        self._pending_data = {}
        self._last_stats = {}
        self._set_params_enabled(True)
        self.animation_canvas.reset()
        self.graphs_panel.reset()
        self.results_graphs.reset()
        self._stack.setCurrentIndex(0)
        self.statusBar().showMessage(
            "  Ready  \u2502  Configure parameters and press "
            "\u25b6 Run Simulation")

    def _on_finished(self):
        self._running = False
        self._paused = False
        self.sim_pause_btn.setText("\u23f8  Pause")
        self._show_results()

    # ══════════════════════════════════════════════════
    # RESULTS SCREEN POPULATION
    # ══════════════════════════════════════════════════

    def _show_results(self):
        d = self._last_stats
        t = d.get('time', 0)
        h, m = int(t // 60), int(t % 60)

        summary = (
            f"<h3 style='color:#065F46;'>"
            f"\U0001f4ca  Final Statistics</h3>"
            f"<table cellpadding='6' style='font-size:14px;'>"
            f"<tr><td><b>Simulation Time:</b></td>"
            f"<td>{h} hrs {m} min</td></tr>"
            f"<tr><td><b>Total Arrivals:</b></td>"
            f"<td>{d.get('total_arrivals',0)}</td></tr>"
            f"<tr><td><b>Total Discharged:</b></td>"
            f"<td>{d.get('total_discharged',0)}</td></tr>"
            f"<tr><td><b>Patients Still in System:</b></td>"
            f"<td>{d.get('patients_in_system',0)}</td></tr>"
            f"<tr><td colspan='2'><hr></td></tr>"
            f"<tr><td><b>Avg Wait for Bed:</b></td>"
            f"<td>{d.get('avg_wait',0):.1f} min</td></tr>"
            f"<tr><td><b>Avg Length of Stay:</b></td>"
            f"<td>{d.get('avg_los',0):.1f} min</td></tr>"
            f"<tr><td colspan='2'><hr></td></tr>"
            f"<tr><td><b>Triage Utilization:</b></td>"
            f"<td>{d.get('triage_util',0):.1f} %</td></tr>"
            f"<tr><td><b>Admin Utilization:</b></td>"
            f"<td>{d.get('admin_util',0):.1f} %</td></tr>"
            f"<tr><td><b>Bed Utilization:</b></td>"
            f"<td>{d.get('bed_util',0):.1f} %</td></tr>"
            f"<tr><td><b>Doctor Utilization:</b></td>"
            f"<td>{d.get('doctor_util',0):.1f} %</td></tr>"
            f"</table>"
        )
        self.results_card.setText(summary)

        # Copy final graph data to results screen
        self.results_graphs.update_from_data(d)

        self._stack.setCurrentIndex(2)
        self.statusBar().showMessage(
            "  Finished  \u2502  Simulation complete \u2713")

    # ══════════════════════════════════════════════════
    # OVERRIDES
    # ══════════════════════════════════════════════════

    def closeEvent(self, event):
        self.sim_controller.stop()
        event.accept()


# ═══════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════

def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(ARENA_STYLE)

    window = ERSimulationApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
