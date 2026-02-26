"""
Real-Time Graphs Panel
Matplotlib charts embedded in PyQt5 for queue length, utilization, and throughput.
"""

from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QGroupBox, QSizePolicy
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import matplotlib
matplotlib.use('Qt5Agg')      # Ensure Qt5 backend
matplotlib.rcParams.update({
    'font.size': 8,
    'axes.titlesize': 9,
    'axes.labelsize': 8,
    'xtick.labelsize': 7,
    'ytick.labelsize': 7,
    'legend.fontsize': 7,
    'figure.autolayout': True,
})


# ═══════════════════════════════════════════════════════
# BASE CHART
# ═══════════════════════════════════════════════════════

class BaseChart(FigureCanvasQTAgg):
    def __init__(self, title: str = '', figsize=(4.5, 2.5)):
        self.fig = Figure(figsize=figsize, dpi=100)
        self.fig.patch.set_facecolor('#FFFFFF')
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._title = title

    def reset(self):
        self.ax.clear()
        self.draw_idle()


# ═══════════════════════════════════════════════════════
# 1. QUEUE LENGTH OVER TIME
# ═══════════════════════════════════════════════════════

class QueueLengthChart(BaseChart):
    def __init__(self):
        super().__init__('Queue Lengths Over Time')
        self.time_data = []
        self.triage_data = []
        self.bed_data = []
        self.doctor_data = []
        self._max_points = 600  # Keep last N points for performance

    def reset(self):
        self.time_data.clear()
        self.triage_data.clear()
        self.bed_data.clear()
        self.doctor_data.clear()
        super().reset()

    def update_data(self, sim_time, triage_q, bed_q, doctor_q):
        self.time_data.append(sim_time / 60)  # hours
        self.triage_data.append(triage_q)
        self.bed_data.append(bed_q)
        self.doctor_data.append(doctor_q)

        # Trim for performance
        if len(self.time_data) > self._max_points:
            self.time_data = self.time_data[-self._max_points:]
            self.triage_data = self.triage_data[-self._max_points:]
            self.bed_data = self.bed_data[-self._max_points:]
            self.doctor_data = self.doctor_data[-self._max_points:]

        self.ax.clear()
        self.ax.plot(self.time_data, self.triage_data,
                     label='Triage', color='#8B5CF6', linewidth=1.5)
        self.ax.plot(self.time_data, self.bed_data,
                     label='Bed Queue', color='#F59E0B', linewidth=1.5)
        self.ax.plot(self.time_data, self.doctor_data,
                     label='Doctor Queue', color='#10B981', linewidth=1.5)
        self.ax.set_title(self._title, fontweight='bold')
        self.ax.set_xlabel('Time (hours)')
        self.ax.set_ylabel('Queue Length')
        self.ax.legend(loc='upper left')
        self.ax.grid(True, alpha=0.3)
        self.ax.set_xlim(left=0)
        self.ax.set_ylim(bottom=0)
        self.draw_idle()


# ═══════════════════════════════════════════════════════
# 2. RESOURCE UTILIZATION (BAR)
# ═══════════════════════════════════════════════════════

class ResourceUtilChart(BaseChart):
    def __init__(self):
        super().__init__('Resource Utilization')

    def update_data(self, triage_util, admin_util, bed_util, doctor_util):
        self.ax.clear()

        resources = ['Triage\nNurse', 'Admin\nStaff', 'ER\nBeds', 'Doctors']
        values = [triage_util, admin_util, bed_util, doctor_util]
        colors = ['#8B5CF6', '#06B6D4', '#EF4444', '#10B981']

        bars = self.ax.bar(resources, values, color=colors, alpha=0.8,
                           edgecolor='white', linewidth=0.8)
        self.ax.set_title(self._title, fontweight='bold')
        self.ax.set_ylabel('Utilization (%)')
        self.ax.set_ylim(0, 110)
        self.ax.axhline(y=85, color='#DC2626', linestyle='--',
                        linewidth=1, label='Target 85 %')
        self.ax.legend(loc='upper right')
        self.ax.grid(axis='y', alpha=0.3)

        for bar, val in zip(bars, values):
            self.ax.text(bar.get_x() + bar.get_width() / 2,
                         bar.get_height() + 1.5,
                         f'{val:.1f}%', ha='center', va='bottom',
                         fontsize=7, fontweight='bold')
        self.draw_idle()


# ═══════════════════════════════════════════════════════
# 3. THROUGHPUT (CUMULATIVE ARRIVALS / DISCHARGED)
# ═══════════════════════════════════════════════════════

class ThroughputChart(BaseChart):
    def __init__(self):
        super().__init__('Throughput')
        self.time_data = []
        self.arrivals_data = []
        self.discharged_data = []
        self._max_points = 600

    def reset(self):
        self.time_data.clear()
        self.arrivals_data.clear()
        self.discharged_data.clear()
        super().reset()

    def update_data(self, sim_time, arrivals, discharged):
        self.time_data.append(sim_time / 60)
        self.arrivals_data.append(arrivals)
        self.discharged_data.append(discharged)

        if len(self.time_data) > self._max_points:
            self.time_data = self.time_data[-self._max_points:]
            self.arrivals_data = self.arrivals_data[-self._max_points:]
            self.discharged_data = self.discharged_data[-self._max_points:]

        self.ax.clear()
        self.ax.plot(self.time_data, self.arrivals_data,
                     label='Arrivals', color='#3B82F6', linewidth=2)
        self.ax.plot(self.time_data, self.discharged_data,
                     label='Discharged', color='#8B5CF6', linewidth=2)
        self.ax.fill_between(self.time_data,
                             self.arrivals_data, self.discharged_data,
                             alpha=0.2, color='#F59E0B', label='In System')
        self.ax.set_title(self._title, fontweight='bold')
        self.ax.set_xlabel('Time (hours)')
        self.ax.set_ylabel('Cumulative Count')
        self.ax.legend(loc='upper left')
        self.ax.grid(True, alpha=0.3)
        self.ax.set_xlim(left=0)
        self.ax.set_ylim(bottom=0)
        self.draw_idle()


# ═══════════════════════════════════════════════════════
# COMPOSITE GRAPHS PANEL
# ═══════════════════════════════════════════════════════

class GraphsPanel(QWidget):
    """Bottom panel containing the three charts side by side."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(260)
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 0, 4, 4)

        group = QGroupBox("Real-Time Statistics & Graphs")
        group.setFont(QFont('Segoe UI', 10, QFont.Bold))
        h_layout = QHBoxLayout()
        h_layout.setSpacing(6)

        self.queue_chart = QueueLengthChart()
        self.util_chart = ResourceUtilChart()
        self.throughput_chart = ThroughputChart()

        h_layout.addWidget(self.queue_chart)
        h_layout.addWidget(self.util_chart)
        h_layout.addWidget(self.throughput_chart)

        group.setLayout(h_layout)
        outer.addWidget(group)

    # ── public API ────────────────────────────────────

    def update_from_data(self, data: dict):
        """Single entry-point called by the main window."""
        sim_time = data.get('time', 0)
        self.queue_chart.update_data(
            sim_time,
            data.get('triage_queue', 0),
            data.get('bed_queue', 0),
            data.get('doctor_queue', 0),
        )
        self.util_chart.update_data(
            data.get('triage_util', 0),
            data.get('admin_util', 0),
            data.get('bed_util', 0),
            data.get('doctor_util', 0),
        )
        self.throughput_chart.update_data(
            sim_time,
            data.get('total_arrivals', 0),
            data.get('total_discharged', 0),
        )

    def reset(self):
        self.queue_chart.reset()
        self.util_chart.reset()
        self.throughput_chart.reset()
