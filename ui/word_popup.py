from PyQt5.QtWidgets import QFrame, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt, QTimer, QPoint, pyqtSignal

from ui.styles import WORD_POPUP_STYLE, COPY_BUTTON_STYLE


class WordInfoPopup(QFrame):
    """Popup showing Korean word meanings when user clicks a Korean word."""

    pick_requested = pyqtSignal(str)  # emits lemma

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("wordPopup")
        self.setWindowFlags(Qt.ToolTip | Qt.WindowStaysOnTopHint)
        self.setStyleSheet(WORD_POPUP_STYLE)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(10, 8, 10, 8)
        self._layout.setSpacing(4)

        self._auto_hide_timer = QTimer(self)
        self._auto_hide_timer.timeout.connect(self.hide)
        self._auto_hide_timer.setSingleShot(True)

    def show_word(self, word: str, definitions: list, pos: QPoint,
                  lemma: str = None):
        """Display word information at the given screen position."""
        # Clear previous content
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Word header
        header = QLabel(f"<b style='font-size:16px; color:#FFD700;'>{word}</b>")
        header.setTextFormat(Qt.RichText)
        self._layout.addWidget(header)

        if not definitions:
            no_def = QLabel("<i style='color:#999;'>No definitions found</i>")
            no_def.setTextFormat(Qt.RichText)
            self._layout.addWidget(no_def)
        else:
            for i, defn in enumerate(definitions[:5]):
                if isinstance(defn, dict):
                    pos_tag = defn.get("pos", "")
                    english = defn.get("english", "")
                elif isinstance(defn, (tuple, list)):
                    pos_tag = defn[2] if len(defn) > 2 else ""
                    english = defn[1] if len(defn) > 1 else str(defn[0])
                else:
                    pos_tag = ""
                    english = str(defn)

                text = f"{i + 1}. "
                if pos_tag:
                    text += f"[{pos_tag}] "
                text += english

                line = QLabel(text)
                line.setStyleSheet("color: #DDD; font-size: 12px;")
                line.setWordWrap(True)
                self._layout.addWidget(line)

        # "Add to Review" button
        pick_btn = QPushButton("Add to Review")
        pick_btn.setStyleSheet(
            "QPushButton { background: rgba(50,50,80,140); color: #FFD700;"
            "  border: 1px solid rgba(255,215,0,40); border-radius: 4px;"
            "  padding: 3px 10px; font-size: 11px; }"
            "QPushButton:hover { background: rgba(70,70,110,200);"
            "  border: 1px solid rgba(255,215,0,80); }"
        )
        pick_lemma = lemma or word
        pick_btn.clicked.connect(lambda: self._on_pick(pick_lemma))
        self._layout.addWidget(pick_btn)

        self.adjustSize()
        self.move(pos)
        self.show()
        self._auto_hide_timer.start(8000)

    def _on_pick(self, lemma: str):
        self.pick_requested.emit(lemma)
        self.hide()

    def mousePressEvent(self, event):
        """Hide popup when clicked."""
        self.hide()
        super().mousePressEvent(event)
