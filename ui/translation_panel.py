from PyQt5.QtWidgets import QLabel
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QCursor


class KoreanTextLabel(QLabel):
    """
    QLabel that renders each Korean word as a clickable link.
    Uses rich-text <a> tags so Qt handles wrapping and hit-testing correctly.
    """

    word_clicked = pyqtSignal(str, object)  # (word, global_pos)

    LINK_STYLE = "color:{color}; text-decoration:none;"

    def __init__(self, text="", color="#FFD700", parent=None):
        super().__init__(parent)
        self._color = color
        self._raw_text = ""
        self.setWordWrap(True)
        self.setTextFormat(Qt.RichText)
        self.setOpenExternalLinks(False)
        self.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
        self.linkActivated.connect(self._on_link)
        if text:
            self.set_korean_text(text)

    def set_korean_text(self, text: str):
        self._raw_text = text
        style = self.LINK_STYLE.format(color=self._color)
        words = text.split()
        parts = [f'<a href="{w}" style="{style}">{w}</a>' for w in words]
        self.setText(" ".join(parts))
        if words:
            self.setCursor(Qt.PointingHandCursor)
        else:
            self.unsetCursor()

    def raw_text(self) -> str:
        return self._raw_text

    def _on_link(self, word: str):
        self.word_clicked.emit(word, QCursor.pos())


# Keep backward-compatible alias
ClickableLabel = KoreanTextLabel
