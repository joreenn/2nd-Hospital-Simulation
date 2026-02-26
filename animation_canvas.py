"""
Animated Floor Plan Canvas
Renders the ER floor plan background and all moving entities.
"""

import math
from PyQt5.QtWidgets import QWidget, QSizePolicy
from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPolygonF,
    QLinearGradient, QPainterPath, QRadialGradient
)


# ═══════════════════════════════════════════════════════
# FLOOR PLAN DEFINITIONS
# ═══════════════════════════════════════════════════════

# Logical canvas is 1000 × 960; widget scales to fit.
CANVAS_W, CANVAS_H = 1000, 960

ROOMS = [
    # (label, x, y, w, h, fill_color, border_color)
    ('Entrance / Ambulance Bay', 380, 10, 240, 60, '#DBEAFE', '#3B82F6'),
    ('Triage', 400, 100, 200, 60, '#EDE9FE', '#8B5CF6'),
    ('Reception', 750, 50, 180, 70, '#CFFAFE', '#06B6D4'),
    ('Waiting Area', 350, 190, 300, 60, '#FEF3C7', '#F59E0B'),
]

BEDS = [
    # (label, x, y, w, h)
    ('Bed 1', 90, 190, 120, 60),
    ('Bed 2', 90, 290, 120, 60),
    ('Bed 3', 90, 390, 120, 60),
    ('Bed 4', 90, 490, 120, 60),
    ('Bed 5', 90, 590, 120, 60),
    ('Bed 6', 780, 190, 120, 60),
    ('Bed 7', 780, 290, 120, 60),
    ('Bed 8', 780, 390, 120, 60),
    ('Bed 9', 780, 490, 120, 60),
    ('Bed 10', 780, 590, 120, 60),
]

STATION = ('Doctor / Nurse Station', 380, 360, 240, 80)

EXIT_ZONE = ('Exit', 420, 870, 160, 50)

CORRIDORS = [
    # vertical spine
    (490, 70, 20, 800),
    # left wing
    (210, 200, 280, 10),
    (210, 300, 280, 10),
    (210, 400, 280, 10),
    (210, 500, 280, 10),
    (210, 600, 280, 10),
    # right wing
    (510, 200, 270, 10),
    (510, 300, 270, 10),
    (510, 400, 270, 10),
    (510, 500, 270, 10),
    (510, 600, 270, 10),
]


# ═══════════════════════════════════════════════════════
# ANIMATION CANVAS WIDGET
# ═══════════════════════════════════════════════════════

class AnimationCanvas(QWidget):
    """QWidget that draws the ER floor plan and animating entities."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(500, 400)

        # Entity snapshots (updated from simulation thread via signal)
        self._entities: dict = {'patients': [], 'doctors': [], 'nurses': []}
        self._sim_time: float = 0.0
        self._patients_in_system: int = 0
        self._duration: float = 1440.0

        # Pulse animation counter for idle staff
        self._pulse = 0.0

        # Animation timer (60 FPS)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)  # ~60 FPS

        # Tracker reference (set externally)
        self._tracker = None

    # ── public API ────────────────────────────────────

    def set_tracker(self, tracker):
        """Assign the AnimationTracker so we can call update_positions."""
        self._tracker = tracker

    def update_entities(self, data: dict):
        """Receive new entity data from the simulation controller."""
        self._entities = data.get('entities', self._entities)
        self._sim_time = data.get('time', 0.0)
        self._patients_in_system = data.get('patients_in_system', 0)
        self._duration = data.get('duration', 1440.0)

    def reset(self):
        self._entities = {'patients': [], 'doctors': [], 'nurses': []}
        self._sim_time = 0.0
        self._patients_in_system = 0
        self.update()

    # ── internal ──────────────────────────────────────

    def _tick(self):
        self._pulse += 0.05
        if self._tracker:
            self._tracker.update_positions()
            self._entities = self._tracker.get_snapshot()
        self.update()

    # ── scaling helpers ───────────────────────────────

    def _scale(self) -> tuple:
        w = self.width()
        h = self.height()
        sx = w / CANVAS_W
        sy = h / CANVAS_H
        return sx, sy

    def _sx(self, x, sx):
        return x * sx

    def _sy(self, y, sy):
        return y * sy

    # ── paint ─────────────────────────────────────────

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        sx, sy = self._scale()

        self._draw_background(painter, sx, sy)
        self._draw_corridors(painter, sx, sy)
        self._draw_rooms(painter, sx, sy)
        self._draw_beds(painter, sx, sy)
        self._draw_station(painter, sx, sy)
        self._draw_exit(painter, sx, sy)
        self._draw_entities(painter, sx, sy)
        self._draw_hud(painter, sx, sy)

        painter.end()

    # ── background ────────────────────────────────────

    def _draw_background(self, p: QPainter, sx, sy):
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0, QColor('#F8FAFC'))
        grad.setColorAt(1, QColor('#E2E8F0'))
        p.fillRect(self.rect(), grad)

        # Grid
        p.setPen(QPen(QColor(200, 200, 200, 40), 1))
        step = 50
        for x in range(0, CANVAS_W, step):
            p.drawLine(int(x * sx), 0, int(x * sx), self.height())
        for y in range(0, CANVAS_H, step):
            p.drawLine(0, int(y * sy), self.width(), int(y * sy))

    # ── corridors ─────────────────────────────────────

    def _draw_corridors(self, p: QPainter, sx, sy):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#F1F5F9'))
        for cx, cy, cw, ch in CORRIDORS:
            p.drawRect(QRectF(cx * sx, cy * sy, cw * sx, ch * sy))

    # ── rooms ─────────────────────────────────────────

    def _draw_rooms(self, p: QPainter, sx, sy):
        for label, rx, ry, rw, rh, fill, border in ROOMS:
            rect = QRectF(rx * sx, ry * sy, rw * sx, rh * sy)
            p.setPen(QPen(QColor(border), 2))
            p.setBrush(QColor(fill))
            p.drawRoundedRect(rect, 8, 8)
            p.setPen(QColor('#374151'))
            p.setFont(QFont('Segoe UI', max(7, int(9 * min(sx, sy))),
                            QFont.Bold))
            p.drawText(rect, Qt.AlignCenter, label)

    # ── beds ──────────────────────────────────────────

    def _draw_beds(self, p: QPainter, sx, sy):
        for label, bx, by, bw, bh in BEDS:
            rect = QRectF(bx * sx, by * sy, bw * sx, bh * sy)
            p.setPen(QPen(QColor('#DC2626'), 2))
            p.setBrush(QColor('#FEE2E2'))
            p.drawRoundedRect(rect, 6, 6)
            # bed icon
            inner = QRectF((bx + 10) * sx, (by + 15) * sy,
                           (bw - 20) * sx, (bh - 30) * sy)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#FECACA'))
            p.drawRoundedRect(inner, 3, 3)
            # label
            p.setPen(QColor('#991B1B'))
            p.setFont(QFont('Segoe UI', max(6, int(8 * min(sx, sy))),
                            QFont.Bold))
            p.drawText(rect, Qt.AlignCenter, label)

    # ── station ───────────────────────────────────────

    def _draw_station(self, p: QPainter, sx, sy):
        label, stx, sty, stw, sth = STATION
        rect = QRectF(stx * sx, sty * sy, stw * sx, sth * sy)
        p.setPen(QPen(QColor('#059669'), 2))
        p.setBrush(QColor('#D1FAE5'))
        p.drawRoundedRect(rect, 8, 8)
        p.setPen(QColor('#065F46'))
        p.setFont(QFont('Segoe UI', max(7, int(9 * min(sx, sy))),
                        QFont.Bold))
        p.drawText(rect, Qt.AlignCenter, label)

    # ── exit ──────────────────────────────────────────

    def _draw_exit(self, p: QPainter, sx, sy):
        label, ex, ey, ew, eh = EXIT_ZONE
        rect = QRectF(ex * sx, ey * sy, ew * sx, eh * sy)
        p.setPen(QPen(QColor('#6B7280'), 2))
        p.setBrush(QColor('#F3F4F6'))
        p.drawRoundedRect(rect, 6, 6)
        p.setPen(QColor('#374151'))
        p.setFont(QFont('Segoe UI', max(7, int(9 * min(sx, sy))),
                        QFont.Bold))
        p.drawText(rect, Qt.AlignCenter, label)

    # ── entities ──────────────────────────────────────

    def _draw_entities(self, p: QPainter, sx, sy):
        for ent in self._entities.get('patients', []):
            self._draw_one(p, ent, sx, sy)
        for ent in self._entities.get('nurses', []):
            self._draw_one(p, ent, sx, sy)
        for ent in self._entities.get('doctors', []):
            self._draw_one(p, ent, sx, sy)

    def _draw_one(self, p: QPainter, e: dict, sx, sy):
        x = e['x'] * sx
        y = e['y'] * sy
        s = e['size'] * min(sx, sy)
        color = QColor(e['color'])
        shape = e['shape']

        # Glow for active staff
        if e.get('status') in ('treating',):
            glow = QRadialGradient(x, y, s * 2)
            glow.setColorAt(0, QColor(color.red(), color.green(),
                                      color.blue(), 60))
            glow.setColorAt(1, QColor(color.red(), color.green(),
                                      color.blue(), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QPointF(x, y), s * 2, s * 2)

        p.setPen(QPen(QColor('#FFFFFF'), 1.5))
        p.setBrush(color)

        if shape == 'circle':
            # Slight pulse for waiting
            r = s / 2
            if e.get('status') == 'waiting':
                r += math.sin(self._pulse * 3 + e['id']) * 1.5
            p.drawEllipse(QPointF(x, y), r, r)

        elif shape == 'star':
            self._draw_star(p, x, y, s / 2, 5)

        elif shape == 'diamond':
            half = s / 2
            poly = QPolygonF([
                QPointF(x, y - half),
                QPointF(x + half, y),
                QPointF(x, y + half),
                QPointF(x - half, y),
            ])
            p.drawPolygon(poly)

        # Label
        lbl = e.get('label', '')
        if lbl:
            p.setPen(QColor('#FFFFFF'))
            p.setFont(QFont('Segoe UI', max(6, int(7 * min(sx, sy))),
                            QFont.Bold))
            fm = p.fontMetrics()
            tw = fm.horizontalAdvance(lbl)
            p.drawText(int(x - tw / 2), int(y + fm.ascent() / 2 - 1), lbl)

    def _draw_star(self, p: QPainter, cx, cy, r, points=5):
        poly = QPolygonF()
        for i in range(points * 2):
            angle = math.pi / 2 + i * math.pi / points
            radius = r if i % 2 == 0 else r * 0.45
            poly.append(QPointF(cx + radius * math.cos(angle),
                                cy - radius * math.sin(angle)))
        p.drawPolygon(poly)

    # ── HUD overlay ───────────────────────────────────

    def _draw_hud(self, p: QPainter, sx, sy):
        # Time & patient count
        hrs = int(self._sim_time // 60)
        mins = int(self._sim_time % 60)
        secs = int((self._sim_time * 60) % 60)
        total_hrs = int(self._duration // 60)

        time_str = (f"Time: {hrs:02d}:{mins:02d}:{secs:02d} "
                    f"/ {total_hrs:02d}:00:00")
        count_str = f"Patients in System: {self._patients_in_system}"

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawRoundedRect(QRectF(10, self.height() - 60,
                                 300 * sx, 50), 8, 8)

        p.setPen(QColor('#FFFFFF'))
        p.setFont(QFont('Consolas', max(9, int(11 * min(sx, sy))),
                        QFont.Bold))
        p.drawText(int(20), int(self.height() - 38), time_str)
        p.setFont(QFont('Consolas', max(8, int(10 * min(sx, sy)))))
        p.drawText(int(20), int(self.height() - 18), count_str)

        # Legend
        legend_x = self.width() - int(200 * sx)
        legend_y = self.height() - 55
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawRoundedRect(QRectF(legend_x - 10, legend_y - 5,
                                 190 * sx, 52), 8, 8)

        items = [
            ('●', '#3B82F6', 'Patient'),
            ('★', '#10B981', 'Doctor'),
            ('◆', '#06B6D4', 'Nurse'),
        ]
        font = QFont('Segoe UI', max(7, int(9 * min(sx, sy))))
        p.setFont(font)
        for i, (sym, col, lbl) in enumerate(items):
            yy = legend_y + 12 + i * 15
            p.setPen(QColor(col))
            p.drawText(legend_x, int(yy), sym)
            p.setPen(QColor('#FFFFFF'))
            p.drawText(legend_x + 18, int(yy), lbl)
