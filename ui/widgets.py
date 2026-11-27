"""Годовые сетки активности и рисованные огоньки серий."""

from datetime import date, timedelta

from PyQt6.QtCore import Qt, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import QWidget

from stats import flame_color

EMPTY_COLOR = "#ebedf0"
CELL = 13          # размер квадратика
GAP = 3            # зазор между квадратиками
X0 = 36            # отступ слева под подписи дней недели
Y0 = 30            # отступ сверху под подписи месяцев
WEEKS = 52

MONTH_NAMES = ["янв", "фев", "мар", "апр", "май", "июн",
               "июл", "авг", "сен", "окт", "ноя", "дек"]


def flame_pixmap(streak, size=14):
    """Огонёк, нарисованный кодом, окрашенный по уровню серии."""
    color = flame_color(streak)
    if color is None:
        return QPixmap()
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    path = QPainterPath()
    path.moveTo(size * 0.5, size * 0.04)
    path.cubicTo(size * 0.92, size * 0.44,
                 size * 0.86, size * 0.78,
                 size * 0.5, size * 0.96)
    path.cubicTo(size * 0.14, size * 0.78,
                 size * 0.08, size * 0.44,
                 size * 0.5, size * 0.04)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawPath(path)

    painter.setBrush(QColor(255, 255, 255, 140))
    painter.drawEllipse(
        QRectF(size * 0.40, size * 0.55, size * 0.20, size * 0.30))

    painter.end()
    return pixmap


def list_icon(habit_color, streak, dot=10, flame_size=14):
    """Иконка для списка: цветная точка привычки + огонёк серии рядом."""
    height = max(dot, flame_size)
    pixmap = QPixmap(dot + 4 + flame_size, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(habit_color))
    painter.drawEllipse(1, (height - dot) // 2, dot, dot)
    flame = flame_pixmap(streak, flame_size)
    if not flame.isNull():
        painter.drawPixmap(dot + 3, (height - flame_size) // 2, flame)
    painter.end()
    return QIcon(pixmap)


def _draw_week_frame(painter, first_monday, today):
    """Подписи дней недели и месяцев — общие для обеих сеток."""
    for row, name in enumerate(["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]):
        painter.setPen(QColor("#6b7280"))
        painter.drawText(0, int(Y0 + row * (CELL + GAP)),
                         X0 - 4, CELL + GAP,
                         Qt.AlignmentFlag.AlignVCenter, name)

    prev_month = None
    for col in range(WEEKS):
        day = first_monday + timedelta(weeks=col)
        if day.month != prev_month:
            prev_month = day.month
            painter.setPen(QColor("#6b7280"))
            painter.drawText(int(X0 + col * (CELL + GAP)), 0,
                             CELL * 4, Y0 - 4,
                             Qt.AlignmentFlag.AlignLeft,
                             MONTH_NAMES[day.month - 1])


class HeatmapGrid(QWidget):
    """Сетка одной привычки на 52 недели: клик ставит или снимает отметку."""

    day_clicked = pyqtSignal(object)  # передаёт дату (datetime.date)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.weeks = WEEKS
        self.done = set()          # строки дат формата YYYY-MM-DD
        self.color = "#10b981"
        self._rects = {}           # дата -> нарисованный прямоугольник

        width = X0 + WEEKS * (CELL + GAP) + 6
        height = Y0 + 7 * (CELL + GAP) + 10
        self.setFixedSize(width, height)

    def refresh(self, dates, color):
        self.done = set(dates)
        self.color = color or "#10b981"
        self.update()

    def _first_monday(self):
        today = date.today()
        return (today - timedelta(days=today.weekday())
                - timedelta(weeks=self.weeks - 1))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        monday = self._first_monday()
        _draw_week_frame(painter, monday, date.today())

        today = date.today()
        painter.setPen(Qt.PenStyle.NoPen)
        self._rects = {}
        for col in range(self.weeks):
            for row in range(7):
                day = monday + timedelta(weeks=col, days=row)
                if day > today:
                    continue
                filled = str(day) in self.done
                painter.setBrush(QColor(self.color if filled else EMPTY_COLOR))
                rect = QRectF(X0 + col * (CELL + GAP),
                              Y0 + row * (CELL + GAP), CELL, CELL)
                painter.drawRoundedRect(rect, 2, 2)
                self._rects[day] = rect

    def mousePressEvent(self, event):
        pos = event.position()
        for day, rect in self._rects.items():
            if rect.contains(pos):
                self.day_clicked.emit(day)
                break
        super().mousePressEvent(event)


class CombinedHeatmap(QWidget):
    """Общая сетка года по всем привычкам.

    Каждый квадратик разделён на горизонтальные полоски по числу
    выполненных в этот день привычек — чем больше сделано, тем
    «богаче» и насыщеннее квадратик.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.weeks = WEEKS
        self._habit_colors = []    # [(habit_id, color), ...]
        self._done = {}            # habit_id -> {строка даты, ...}

        width = X0 + WEEKS * (CELL + GAP) + 6
        height = Y0 + 7 * (CELL + GAP) + 10
        self.setFixedSize(width, height)

    def refresh(self, habit_colors, done_map):
        self._habit_colors = habit_colors
        self._done = done_map
        self.update()

    def _first_monday(self):
        today = date.today()
        return (today - timedelta(days=today.weekday())
                - timedelta(weeks=self.weeks - 1))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        monday = self._first_monday()
        _draw_week_frame(painter, monday, date.today())

        today = date.today()
        painter.setPen(Qt.PenStyle.NoPen)
        for col in range(self.weeks):
            for row in range(7):
                day = monday + timedelta(weeks=col, days=row)
                if day > today:
                    continue
                colors = [color for habit_id, color in self._habit_colors
                          if str(day) in self._done.get(habit_id, ())]
                x = X0 + col * (CELL + GAP)
                y = Y0 + row * (CELL + GAP)
                if not colors:
                    painter.setBrush(QColor(EMPTY_COLOR))
                    painter.drawRoundedRect(QRectF(x, y, CELL, CELL), 2, 2)
                    continue
                stripe_h = CELL / len(colors)
                for i, color in enumerate(colors):
                    painter.setBrush(QColor(color))
                    painter.drawRoundedRect(
                        QRectF(x, y + i * stripe_h, CELL, stripe_h), 1, 1)
