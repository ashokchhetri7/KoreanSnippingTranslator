import logging

from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtCore import Qt, QRect, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QFont, QCursor, QBrush

logger = logging.getLogger(__name__)


class RegionSelector(QWidget):
    """
    Screen region selector — lightweight snipping tool.

    On Windows, showFullScreen() + WA_TranslucentBackground produces a
    black screen. Instead we use show() with explicit geometry covering
    all monitors, and paint a near-transparent fill (alpha=1) so the
    compositor keeps the window alive and mouse events are received
    everywhere.
    """

    region_selected = pyqtSignal(int, int, int, int)  # left, top, width, height
    selection_cancelled = pyqtSignal()

    MIN_SIZE = 20

    def __init__(self):
        super().__init__()
        self._start_pos = None
        self._current_pos = None
        self._selection = QRect()
        self._is_selecting = False
        self._setup_window()

    def _setup_window(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(QCursor(Qt.CrossCursor))

    def start_selection(self):
        """Show the selector overlay covering all screens."""
        self._start_pos = None
        self._current_pos = None
        self._selection = QRect()
        self._is_selecting = False

        # Cover all screens
        screen_geo = QApplication.primaryScreen().geometry()
        for screen in QApplication.screens():
            screen_geo = screen_geo.united(screen.geometry())
        self.setGeometry(screen_geo)

        # Use show() NOT showFullScreen() — fullscreen breaks transparency on Windows
        self.show()
        self.activateWindow()
        self.raise_()

    def _cancel(self):
        self._start_pos = None
        self._current_pos = None
        self._selection = QRect()
        self._is_selecting = False
        self.hide()
        self.selection_cancelled.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        geo = self.rect()

        # Near-transparent fill over entire screen so Windows keeps the
        # window surface alive and delivers mouse events everywhere.
        # Alpha=1 is invisible to the eye but enough for the compositor.
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 0, 0, 1)))
        painter.drawRect(geo)

        # Selection rectangle
        if not self._selection.isNull() and self._selection.width() > 0 and self._selection.height() > 0:
            sel = self._selection

            # Light fill inside selection
            painter.setBrush(QBrush(QColor(0, 120, 255, 25)))
            painter.drawRect(sel)

            # Solid blue border
            pen = QPen(QColor(0, 120, 255), 2, Qt.SolidLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(sel)

            # Corner handles
            hs = 7
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(0, 120, 255)))
            for corner in [sel.topLeft(), sel.topRight(), sel.bottomLeft(), sel.bottomRight()]:
                painter.drawRect(corner.x() - hs // 2, corner.y() - hs // 2, hs, hs)

            # Size label
            size_text = f"  {sel.width()} x {sel.height()}  "
            font = QFont("Segoe UI", 10)
            font.setBold(True)
            painter.setFont(font)
            fm = painter.fontMetrics()
            text_rect = fm.boundingRect(size_text)

            label_x = sel.left()
            label_y = sel.top() - text_rect.height() - 8
            if label_y < 5:
                label_y = sel.bottom() + 6

            pill_rect = QRect(
                label_x, label_y,
                text_rect.width() + 8, text_rect.height() + 4,
            )
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(0, 0, 0, 200)))
            painter.drawRoundedRect(pill_rect, 4, 4)
            painter.setPen(QPen(QColor(255, 255, 255)))
            painter.drawText(pill_rect.left() + 4, pill_rect.top() + fm.ascent() + 2, size_text)

        # Instruction bar at top center
        bar_height = 36
        bar_width = 420
        bar_x = (geo.width() - bar_width) // 2
        bar_y = 12
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 0, 0, 200)))
        painter.drawRoundedRect(bar_x, bar_y, bar_width, bar_height, 8, 8)

        painter.setPen(QPen(QColor(255, 255, 255, 220)))
        painter.setFont(QFont("Segoe UI", 11))
        instruction = "KIIP Snipping Tool  |  Drag to select  |  ESC to cancel"
        text_rect = painter.fontMetrics().boundingRect(instruction)
        tx = (geo.width() - text_rect.width()) // 2
        ty = bar_y + (bar_height + text_rect.height()) // 2 - 2
        painter.drawText(tx, ty, instruction)

        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._cancel()
            return
        if event.button() == Qt.LeftButton:
            self._is_selecting = True
            self._start_pos = event.globalPos()
            self._current_pos = event.globalPos()
            self._selection = QRect()
            self.update()

    def mouseMoveEvent(self, event):
        if self._is_selecting and self._start_pos is not None:
            self._current_pos = event.globalPos()
            offset = self.geometry().topLeft()
            self._selection = QRect(
                self._start_pos - offset,
                self._current_pos - offset,
            ).normalized()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._start_pos is not None:
            end_pos = event.globalPos()
            rect = QRect(self._start_pos, end_pos).normalized()
            self._is_selecting = False

            if rect.width() >= self.MIN_SIZE and rect.height() >= self.MIN_SIZE:
                self.hide()
                logger.info(
                    "Region selected: (%d, %d, %d, %d)",
                    rect.left(), rect.top(), rect.width(), rect.height(),
                )
                self.region_selected.emit(
                    rect.left(), rect.top(), rect.width(), rect.height()
                )
            else:
                self._start_pos = None
                self._selection = QRect()
                self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._cancel()
