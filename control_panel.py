"""
Control Panel Widget
Simulation parameters, control buttons, and live status display.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox,
    QDoubleSpinBox, QSlider, QPushButton, QGroupBox,
    QFormLayout, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor


class ControlPanel(QWidget):
    """Left-side panel with parameter inputs, buttons, and live stats."""

    # Signals emitted to main window
    run_clicked = pyqtSignal()
    pause_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    reset_clicked = pyqtSignal()
    step_clicked = pyqtSignal()
    speed_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self.setFixedWidth(280)
        self._build_ui()

    # ══════════════════════════════════════════════════
    # UI CONSTRUCTION
    # ══════════════════════════════════════════════════

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # ── Title ─────────────────────────────────────
        title = QLabel("⚕ ER Simulation")
        title.setFont(QFont('Segoe UI', 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #1E40AF; padding: 4px;")
        layout.addWidget(title)

        layout.addWidget(self._separator())

        # ── Parameters Group ──────────────────────────
        params_group = QGroupBox("Simulation Parameters")
        params_group.setFont(QFont('Segoe UI', 10, QFont.Bold))
        form = QFormLayout()
        form.setSpacing(6)

        self.beds_spin = QSpinBox()
        self.beds_spin.setRange(5, 20)
        self.beds_spin.setValue(10)
        self.beds_spin.setToolTip("Number of ER beds (5–20)")
        form.addRow("Beds:", self.beds_spin)

        self.doctors_spin = QSpinBox()
        self.doctors_spin.setRange(1, 5)
        self.doctors_spin.setValue(2)
        self.doctors_spin.setToolTip("Number of doctors (1–5)")
        form.addRow("Doctors:", self.doctors_spin)

        self.nurses_spin = QSpinBox()
        self.nurses_spin.setRange(2, 8)
        self.nurses_spin.setValue(4)
        self.nurses_spin.setToolTip("Number of nurses (2–8)")
        form.addRow("Nurses:", self.nurses_spin)

        self.arrival_spin = QDoubleSpinBox()
        self.arrival_spin.setRange(2.0, 15.0)
        self.arrival_spin.setValue(6.0)
        self.arrival_spin.setSingleStep(0.5)
        self.arrival_spin.setSuffix(" min")
        self.arrival_spin.setToolTip("Mean interarrival time (minutes)")
        form.addRow("Arrival Rate:", self.arrival_spin)

        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(8, 48)
        self.duration_spin.setValue(24)
        self.duration_spin.setSuffix(" hrs")
        self.duration_spin.setToolTip("Simulation duration in hours")
        form.addRow("Duration:", self.duration_spin)

        self.replications_spin = QSpinBox()
        self.replications_spin.setRange(1, 50)
        self.replications_spin.setValue(1)
        self.replications_spin.setToolTip("Number of replications")
        form.addRow("Replications:", self.replications_spin)

        params_group.setLayout(form)
        layout.addWidget(params_group)

        # ── Speed Slider ──────────────────────────────
        speed_group = QGroupBox("Simulation Speed")
        speed_group.setFont(QFont('Segoe UI', 10, QFont.Bold))
        speed_layout = QVBoxLayout()

        speed_row = QHBoxLayout()
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 100)
        self.speed_slider.setValue(10)
        self.speed_slider.setTickPosition(QSlider.TicksBelow)
        self.speed_slider.setTickInterval(10)
        self.speed_label = QLabel("10×")
        self.speed_label.setFont(QFont('Consolas', 11, QFont.Bold))
        self.speed_label.setMinimumWidth(45)
        speed_row.addWidget(self.speed_slider)
        speed_row.addWidget(self.speed_label)
        speed_layout.addLayout(speed_row)

        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        speed_group.setLayout(speed_layout)
        layout.addWidget(speed_group)

        # ── Control Buttons ───────────────────────────
        btn_group = QGroupBox("Controls")
        btn_group.setFont(QFont('Segoe UI', 10, QFont.Bold))
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(6)

        self.run_btn = QPushButton("▶  Run Simulation")
        self.run_btn.setStyleSheet(
            "QPushButton { background-color: #10B981; color: white;"
            " font-size: 13px; font-weight: bold; padding: 10px; }"
            "QPushButton:hover { background-color: #059669; }"
        )
        self.run_btn.clicked.connect(self.run_clicked.emit)
        btn_layout.addWidget(self.run_btn)

        row1 = QHBoxLayout()

        self.pause_btn = QPushButton("⏸ Pause")
        self.pause_btn.setStyleSheet(
            "QPushButton { background-color: #F59E0B; color: white;"
            " font-weight: bold; padding: 8px; }"
            "QPushButton:hover { background-color: #D97706; }"
        )
        self.pause_btn.clicked.connect(self.pause_clicked.emit)
        row1.addWidget(self.pause_btn)

        self.stop_btn = QPushButton("⏹ Stop")
        self.stop_btn.setStyleSheet(
            "QPushButton { background-color: #EF4444; color: white;"
            " font-weight: bold; padding: 8px; }"
            "QPushButton:hover { background-color: #DC2626; }"
        )
        self.stop_btn.clicked.connect(self.stop_clicked.emit)
        row1.addWidget(self.stop_btn)
        btn_layout.addLayout(row1)

        row2 = QHBoxLayout()

        self.reset_btn = QPushButton("↻ Reset")
        self.reset_btn.setStyleSheet(
            "QPushButton { background-color: #6366F1; color: white;"
            " font-weight: bold; padding: 8px; }"
            "QPushButton:hover { background-color: #4F46E5; }"
        )
        self.reset_btn.clicked.connect(self.reset_clicked.emit)
        row2.addWidget(self.reset_btn)

        self.step_btn = QPushButton("⏭ Step")
        self.step_btn.setStyleSheet(
            "QPushButton { background-color: #8B5CF6; color: white;"
            " font-weight: bold; padding: 8px; }"
            "QPushButton:hover { background-color: #7C3AED; }"
        )
        self.step_btn.clicked.connect(self.step_clicked.emit)
        row2.addWidget(self.step_btn)
        btn_layout.addLayout(row2)

        btn_group.setLayout(btn_layout)
        layout.addWidget(btn_group)

        # ── Simulation Time Display ───────────────────
        time_group = QGroupBox("Simulation Clock")
        time_group.setFont(QFont('Segoe UI', 10, QFont.Bold))
        time_layout = QVBoxLayout()
        self.time_label = QLabel("00:00:00 / 24:00:00")
        self.time_label.setFont(QFont('Consolas', 16, QFont.Bold))
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setStyleSheet(
            "color: #1E40AF; background: #EFF6FF;"
            " border-radius: 6px; padding: 8px;"
        )
        time_layout.addWidget(self.time_label)
        time_group.setLayout(time_layout)
        layout.addWidget(time_group)

        # ── Live Statistics ───────────────────────────
        stats_group = QGroupBox("Current Status")
        stats_group.setFont(QFont('Segoe UI', 10, QFont.Bold))
        stats_layout = QFormLayout()
        stats_layout.setSpacing(4)

        self.stat_patients   = self._stat_label("0")
        self.stat_triage_q   = self._stat_label("0")
        self.stat_bed_q      = self._stat_label("0")
        self.stat_beds       = self._stat_label("0 / 10")
        self.stat_doc_util   = self._stat_label("0.0 %")
        self.stat_nurse_util = self._stat_label("—")
        self.stat_avg_wait   = self._stat_label("0.0 min")
        self.stat_discharged = self._stat_label("0")

        stats_layout.addRow("Patients in System:", self.stat_patients)
        stats_layout.addRow("Triage Queue:", self.stat_triage_q)
        stats_layout.addRow("Bed Queue:", self.stat_bed_q)
        stats_layout.addRow("Beds Occupied:", self.stat_beds)
        stats_layout.addRow("Doctor Util:", self.stat_doc_util)
        stats_layout.addRow("Avg Wait:", self.stat_avg_wait)
        stats_layout.addRow("Discharged:", self.stat_discharged)

        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)

        layout.addStretch()

    # ══════════════════════════════════════════════════
    # HELPERS
    # ══════════════════════════════════════════════════

    def _separator(self) -> QFrame:
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        return line

    def _stat_label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setFont(QFont('Consolas', 10, QFont.Bold))
        lbl.setStyleSheet("color: #1F2937;")
        return lbl

    def _on_speed_changed(self, val):
        self.speed_label.setText(f"{val}×")
        self.speed_changed.emit(val)

    # ══════════════════════════════════════════════════
    # PUBLIC API
    # ══════════════════════════════════════════════════

    def get_parameters(self) -> dict:
        """Return current UI parameter values as a dict."""
        return {
            'beds':         self.beds_spin.value(),
            'doctors':      self.doctors_spin.value(),
            'nurses':       self.nurses_spin.value(),
            'arrival_rate': self.arrival_spin.value(),
            'duration':     self.duration_spin.value(),
            'replications': self.replications_spin.value(),
        }

    def set_parameters_enabled(self, enabled: bool):
        """Lock/unlock parameter inputs during simulation."""
        self.beds_spin.setEnabled(enabled)
        self.doctors_spin.setEnabled(enabled)
        self.nurses_spin.setEnabled(enabled)
        self.arrival_spin.setEnabled(enabled)
        self.duration_spin.setEnabled(enabled)
        self.replications_spin.setEnabled(enabled)

    def update_time(self, sim_time: float, duration: float):
        hrs = int(sim_time // 60)
        mins = int(sim_time % 60)
        secs = int((sim_time * 60) % 60)
        total_hrs = int(duration // 60)
        self.time_label.setText(
            f"{hrs:02d}:{mins:02d}:{secs:02d} / {total_hrs:02d}:00:00"
        )

    def update_stats(self, data: dict):
        """Update live statistics labels from simulation data."""
        self.stat_patients.setText(str(data.get('patients_in_system', 0)))
        self.stat_triage_q.setText(str(data.get('triage_queue', 0)))
        self.stat_bed_q.setText(str(data.get('bed_queue', 0)))
        beds_occ = data.get('beds_occupied', 0)
        beds_tot = data.get('beds_total', 10)
        self.stat_beds.setText(f"{beds_occ} / {beds_tot}")
        self.stat_doc_util.setText(f"{data.get('doctor_util', 0):.1f} %")
        self.stat_avg_wait.setText(f"{data.get('avg_wait', 0):.1f} min")
        self.stat_discharged.setText(str(data.get('total_discharged', 0)))

    def reset_stats(self):
        self.time_label.setText("00:00:00 / 24:00:00")
        self.stat_patients.setText("0")
        self.stat_triage_q.setText("0")
        self.stat_bed_q.setText("0")
        self.stat_beds.setText("0 / 10")
        self.stat_doc_util.setText("0.0 %")
        self.stat_avg_wait.setText("0.0 min")
        self.stat_discharged.setText("0")
