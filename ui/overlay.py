import logging

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout,
    QPushButton, QLabel, QApplication,
)
from PyQt5.QtCore import Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QCursor

from ui.styles import (
    TOOLBAR_STYLE,
    TOOLBAR_BUTTON_STYLE,
    TOOLBAR_STOP_BUTTON_STYLE,
    TOOLBAR_CARDS_BUTTON_STYLE,
    TOOLBAR_SMALL_BUTTON_STYLE,
    TOOLBAR_GRIP_STYLE,
    PIN_ACTIVE_STYLE,
    PIN_INACTIVE_STYLE,
    CLOSE_BUTTON_STYLE,
)

logger = logging.getLogger(__name__)


# --------------- shared helper (imported by ocr_overlay) ---------------

def _build_word_cache(word_info: list, korean_text: str) -> dict:
    """Build a word info cache that maps both morpheme surfaces AND
    space-delimited words to their definitions."""
    cache = {w["surface"]: w for w in word_info}

    for space_word in korean_text.split():
        if space_word in cache:
            continue
        combined_defs = []
        for w in word_info:
            if w["surface"] in space_word and w.get("definitions"):
                combined_defs.extend(w["definitions"])
        if combined_defs:
            cache[space_word] = {
                "surface": space_word,
                "lemma": space_word,
                "pos": "",
                "definitions": tuple(combined_defs),
            }
    return cache


# --------------- compact floating toolbar ---------------

class TranslatorOverlay(QMainWindow):
    """Compact floating toolbar — quick-access buttons for OCR, Cards."""

    ocr_clicked = pyqtSignal()
    ocr_stop_clicked = pyqtSignal()
    flashcard_clicked = pyqtSignal()
    history_clicked = pyqtSignal()

    def __init__(self, config):
        super().__init__()
        self.config = config
        self._drag_position = None
        self._pinned = True
        self._setup_window()
        self._setup_ui()

    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint
            | Qt.FramelessWindowHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        screen = QApplication.primaryScreen().geometry()
        width = 420
        height = 48
        x = screen.width() - width - 20
        y = screen.height() - height - 60
        self.setGeometry(x, y, width, height)
        self.setFixedHeight(height)
        self.setMinimumWidth(320)

    def _setup_ui(self):
        central = QWidget()
        central.setObjectName("toolbarWidget")
        central.setStyleSheet(TOOLBAR_STYLE)
        self.setCentralWidget(central)

        row = QHBoxLayout(central)
        row.setContentsMargins(10, 6, 4, 6)
        row.setSpacing(8)

        # OCR Snip (primary action)
        self.ocr_btn = QPushButton("OCR Snip")
        self.ocr_btn.setStyleSheet(TOOLBAR_BUTTON_STYLE)
        self.ocr_btn.setToolTip("Select screen region for OCR (F9)")
        self.ocr_btn.setFixedHeight(34)
        self.ocr_btn.setCursor(Qt.PointingHandCursor)
        self.ocr_btn.clicked.connect(self.ocr_clicked.emit)
        row.addWidget(self.ocr_btn)

        # Stop OCR (hidden by default)
        self.ocr_stop_btn = QPushButton("Stop OCR")
        self.ocr_stop_btn.setStyleSheet(TOOLBAR_STOP_BUTTON_STYLE)
        self.ocr_stop_btn.setFixedHeight(34)
        self.ocr_stop_btn.setToolTip("Stop OCR translation")
        self.ocr_stop_btn.setCursor(Qt.PointingHandCursor)
        self.ocr_stop_btn.clicked.connect(self.ocr_stop_clicked.emit)
        self.ocr_stop_btn.hide()
        row.addWidget(self.ocr_stop_btn)

        # Cards
        cards_btn = QPushButton("Cards")
        cards_btn.setStyleSheet(TOOLBAR_CARDS_BUTTON_STYLE)
        cards_btn.setToolTip("Open vocabulary flashcards")
        cards_btn.setFixedHeight(34)
        cards_btn.setCursor(Qt.PointingHandCursor)
        cards_btn.clicked.connect(self.flashcard_clicked.emit)
        row.addWidget(cards_btn)

        # History
        history_btn = QPushButton("History")
        history_btn.setStyleSheet(TOOLBAR_SMALL_BUTTON_STYLE)
        history_btn.setToolTip("View translation history in browser")
        history_btn.setFixedHeight(30)
        history_btn.setCursor(Qt.PointingHandCursor)
        history_btn.clicked.connect(self.history_clicked.emit)
        row.addWidget(history_btn)

        row.addStretch()

        # Pin toggle
        self.pin_btn = QPushButton("\U0001F4CC")  # 📌 pinned
        self.pin_btn.setFixedSize(30, 30)
        self.pin_btn.setToolTip("Pinned \u2014 always on top")
        self.pin_btn.setStyleSheet(PIN_ACTIVE_STYLE)
        self.pin_btn.setCursor(Qt.PointingHandCursor)
        self.pin_btn.clicked.connect(self._toggle_pin)
        row.addWidget(self.pin_btn)

        # Close
        close_btn = QPushButton("\u2715")
        close_btn.setObjectName("closeBtn")
        close_btn.setStyleSheet(CLOSE_BUTTON_STYLE)
        close_btn.setFixedSize(30, 30)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        row.addWidget(close_btn)

        # Drag grip (triple-dot handle) — far right
        self._grip = QLabel("\u2807")  # ⠇ braille dots
        self._grip.setStyleSheet(TOOLBAR_GRIP_STYLE)
        self._grip.setFixedWidth(16)
        self._grip.setAlignment(Qt.AlignCenter)
        self._grip.setCursor(QCursor(Qt.SizeAllCursor))
        self._grip.setToolTip("Drag to move")
        row.addWidget(self._grip)

    # ---- Slots ----

    @pyqtSlot(str)
    def on_status_changed(self, status: str):
        is_ocr = status in ("OCR Running", "Loading OCR model...")
        self._set_ocr_running(is_ocr)

    @pyqtSlot(str)
    def on_error(self, error: str):
        logger.error("Pipeline error: %s", error)

    def _set_ocr_running(self, running: bool):
        if running:
            self.ocr_btn.hide()
            self.ocr_stop_btn.show()
        else:
            self.ocr_stop_btn.hide()
            self.ocr_btn.show()

    # ---- Pin ----

    def _toggle_pin(self):
        self._pinned = not self._pinned
        if self._pinned:
            self.pin_btn.setText("\U0001F4CC")  # 📌 pinned
            self.pin_btn.setStyleSheet(PIN_ACTIVE_STYLE)
            self.pin_btn.setToolTip("Pinned \u2014 always on top")
        else:
            self.pin_btn.setText("\U0001F4C4")  # 📄 unpinned
            self.pin_btn.setStyleSheet(PIN_INACTIVE_STYLE)
            self.pin_btn.setToolTip("Unpinned \u2014 click to pin")
        flags = self.windowFlags()
        if self._pinned:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    # ---- Visibility ----

    def toggle_visibility(self):
        self.hide() if self.isVisible() else self.show()

    # ---- Drag (only via grip handle) ----

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            grip_rect = self._grip.geometry()
            if grip_rect.contains(event.pos()):
                self._drag_position = event.globalPos() - self.frameGeometry().topLeft()
                event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_position:
            self.move(event.globalPos() - self._drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_position = None
