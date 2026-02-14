"""
OCR live panel — shows translations near the captured screen region.

Layout (panel above capture region, or below if near top of screen):
    ┌──────────────────────────────────────────────┐
    │ KIIP Snipping Tool           [Re-snip][✕]    │  <- header (draggable)
    │──────────────────────────────────────────────│
    │ 한국어 텍스트 (clickable words)                  │  <- Korean (gold)
    │ English translation text here...             │  <- English (white, selectable)
    ├──────────────────────────────────────────────┤
    │ Text: [KO][EN][All]   Image: [Copy][Save]   │  <- action bar
    ├╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌┤
    ┊           (capture region)                   ┊
    └╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌┘
"""

import logging
import os

import mss
import numpy as np
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
    QApplication, QMenu, QScrollArea, QFileDialog,
)
from PyQt5.QtCore import Qt, QRect, QPoint, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QImage

from ui.translation_panel import KoreanTextLabel
from ui.word_popup import WordInfoPopup
from ui.styles import CONTEXT_MENU_STYLE
from ui.overlay import _build_word_cache

logger = logging.getLogger(__name__)

PANEL_H = 200
HEADER_H = 34  # only the header row is draggable
EDGE = 8

_PANEL_BG = (
    "background-color: rgba(18, 18, 30, 240);"
    "border-top-left-radius: 10px;"
    "border-top-right-radius: 10px;"
)
_PANEL_BG_BOTTOM = (
    "background-color: rgba(18, 18, 30, 240);"
    "border-bottom-left-radius: 10px;"
    "border-bottom-right-radius: 10px;"
)
_BTN = (
    "QPushButton { background: rgba(55,55,85,180); color: #AABBDD;"
    "  border: 1px solid rgba(80,80,120,50); border-radius: 4px;"
    "  padding: 2px 8px; font-size: 11px; }"
    "QPushButton:hover { background: rgba(75,75,115,220); color: #CCDDFF;"
    "  border: 1px solid rgba(110,110,160,80); }"
)
_BTN_CLOSE = (
    "QPushButton { background: rgba(60,60,90,200); color: #FF6666;"
    "  border: none; border-radius: 12px; font-size: 14px; font-weight: bold; }"
    "QPushButton:hover { background: rgba(255,60,60,100); }"
)
_LABEL_GROUP = "color: #667788; font-size: 10px; background: transparent;"


class OcrLivePanel(QWidget):
    """OCR panel with translation display + action toolbar."""

    region_changed = pyqtSignal(int, int, int, int)
    closed = pyqtSignal()
    resnip_requested = pyqtSignal()

    MIN_W = 340
    MIN_CAPTURE_H = 40

    def __init__(self):
        super().__init__()
        self._drag_pos = None
        self._resize_edge = None
        self._word_info_cache = {}
        self._word_popup = WordInfoPopup()
        self._ko_text = ""
        self._en_text = ""
        self._panel_below = False  # True if panel is below capture
        self._setup_window()
        self._build_panel()

    def _setup_window(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setMinimumSize(self.MIN_W, PANEL_H + self.MIN_CAPTURE_H)

    def _build_panel(self):
        self._panel = QWidget(self)
        self._panel.setStyleSheet(_PANEL_BG)
        self._panel.setMouseTracking(True)
        self._panel.setContextMenuPolicy(Qt.CustomContextMenu)
        self._panel.customContextMenuRequested.connect(self._show_context_menu)

        layout = QVBoxLayout(self._panel)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(4)

        # --- Header (only this row is draggable) ---
        header = QHBoxLayout()
        header.setSpacing(6)
        title = QLabel("KIIP Snipping Tool")
        title.setStyleSheet(
            "color: #8899BB; font-size: 11px; font-weight: bold; background: transparent;"
        )
        header.addWidget(title)
        header.addStretch()

        resnip_btn = QPushButton("Re-snip")
        resnip_btn.setToolTip("Re-select region (F9)")
        resnip_btn.setStyleSheet(_BTN)
        resnip_btn.setCursor(Qt.PointingHandCursor)
        resnip_btn.clicked.connect(self._on_resnip)
        header.addWidget(resnip_btn)

        close_btn = QPushButton("\u2715")
        close_btn.setFixedSize(24, 24)
        close_btn.setToolTip("Stop OCR  (ESC)")
        close_btn.setStyleSheet(_BTN_CLOSE)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self._close)
        header.addWidget(close_btn)
        layout.addLayout(header)

        # --- Separator ---
        sep = QWidget()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: rgba(100,100,140,60);")
        layout.addWidget(sep)

        # --- Scrollable translation area ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
            "QScrollBar:vertical {"
            "  background: rgba(40,40,55,80); width: 5px; border-radius: 2px; }"
            "QScrollBar::handle:vertical {"
            "  background: rgba(120,120,160,130); border-radius: 2px; min-height: 20px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        sl = QVBoxLayout(scroll_content)
        sl.setContentsMargins(0, 0, 4, 0)
        sl.setSpacing(6)

        self._korean_label = KoreanTextLabel("", color="#FFD700")
        self._korean_label.setStyleSheet(
            "font-size: 16px;"
            "font-family: 'Malgun Gothic', 'NanumGothic', sans-serif;"
            "background: transparent;"
        )
        self._korean_label.setWordWrap(True)
        self._korean_label.word_clicked.connect(self._on_word_clicked)
        sl.addWidget(self._korean_label)

        self._english_label = QLabel("")
        self._english_label.setStyleSheet(
            "color: #FFFFFF; font-size: 15px; font-weight: bold; background: transparent;"
        )
        self._english_label.setWordWrap(True)
        self._english_label.setTextInteractionFlags(
            Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard
        )
        self._english_label.setCursor(Qt.IBeamCursor)
        sl.addWidget(self._english_label)

        sl.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, stretch=1)

        # --- Action bar (grouped: Text | Image) ---
        sep2 = QWidget()
        sep2.setFixedHeight(1)
        sep2.setStyleSheet("background: rgba(100,100,140,40);")
        layout.addWidget(sep2)

        action_bar = QHBoxLayout()
        action_bar.setSpacing(4)

        # Text group
        lbl_text = QLabel("Text:")
        lbl_text.setStyleSheet(_LABEL_GROUP)
        action_bar.addWidget(lbl_text)

        for label, tip, getter in [
            ("KO",   "Copy Korean text",  lambda: self._ko_text),
            ("EN",   "Copy English text", lambda: self._en_text),
            ("Both", "Copy KO + EN",      lambda: f"{self._ko_text}\n{self._en_text}"),
        ]:
            btn = QPushButton(label)
            btn.setStyleSheet(_BTN)
            btn.setToolTip(tip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(22)
            btn.clicked.connect(lambda checked=False, g=getter: self._copy(g()))
            action_bar.addWidget(btn)

        # Separator
        vsep = QWidget()
        vsep.setFixedWidth(1)
        vsep.setFixedHeight(16)
        vsep.setStyleSheet("background: rgba(100,100,140,50);")
        action_bar.addWidget(vsep)

        # Image group
        lbl_img = QLabel("Image:")
        lbl_img.setStyleSheet(_LABEL_GROUP)
        action_bar.addWidget(lbl_img)

        for label, tip, action in [
            ("Copy", "Copy screenshot to clipboard", self._copy_screenshot),
            ("Save", "Save screenshot to file",      self._save_screenshot),
        ]:
            btn = QPushButton(label)
            btn.setStyleSheet(_BTN)
            btn.setToolTip(tip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(22)
            btn.clicked.connect(action)
            action_bar.addWidget(btn)

        action_bar.addStretch()
        layout.addLayout(action_bar)

    # ----------------------------------------------------------- public API

    def show_at(self, left: int, top: int, width: int, height: int):
        w = max(width, self.MIN_W)

        # Decide: panel above or below capture region
        # If not enough room above, put panel below
        if top - PANEL_H < 10:
            self._panel_below = True
            self.setGeometry(left, top, w, height + PANEL_H)
        else:
            self._panel_below = False
            self.setGeometry(left, top - PANEL_H, w, PANEL_H + height)

        self._sync_panel()
        self._ko_text = ""
        self._en_text = ""
        self._word_info_cache = {}
        self._korean_label.set_korean_text("")
        self._korean_label.setText(
            "<span style='color:#8899BB;font-style:italic;'>Scanning...</span>"
        )
        self._english_label.setText("")
        self.show()
        self.raise_()

    def get_capture_rect(self) -> tuple[int, int, int, int]:
        g = self.geometry()
        if self._panel_below:
            return (g.left(), g.top(), g.width(), g.height() - PANEL_H)
        return (g.left(), g.top() + PANEL_H, g.width(), g.height() - PANEL_H)

    def update_translation(self, korean: str, english: str, word_info=None):
        self._ko_text = korean or ""
        self._en_text = english or ""
        if korean:
            self._korean_label.set_korean_text(korean)
        else:
            self._korean_label.setText(
                "<span style='color:#8899BB;font-style:italic;'>Scanning...</span>"
            )
        self._english_label.setText(english or "")
        if word_info:
            self._word_info_cache = _build_word_cache(word_info, korean or "")

    @pyqtSlot(object)
    def on_translation_ready(self, result):
        if self.isVisible():
            self.update_translation(
                result.korean_text, result.english_text, result.word_info,
            )

    # ----------------------------------------------------------- word lookup

    def _on_word_clicked(self, word: str, global_pos):
        info = self._word_info_cache.get(word)
        if info:
            self._word_popup.show_word(
                word, info.get("definitions", []), global_pos,
                lemma=info.get("lemma"),
            )
        else:
            self._word_popup.show_word(word, [], global_pos)

    # ----------------------------------------------------------- screenshot

    def _grab_region(self) -> QImage | None:
        left, top, w, h = self.get_capture_rect()
        if w <= 0 or h <= 0:
            return None
        try:
            with mss.mss() as sct:
                shot = sct.grab({"left": left, "top": top, "width": w, "height": h})
                arr = np.array(shot)
                rgba = arr.copy()
                rgba[:, :, 0] = arr[:, :, 2]
                rgba[:, :, 2] = arr[:, :, 0]
                h_px, w_px, _ = rgba.shape
                return QImage(
                    rgba.data, w_px, h_px, w_px * 4, QImage.Format_RGBA8888
                ).copy()
        except Exception as e:
            logger.error("Screenshot capture failed: %s", e)
            return None

    def _copy_screenshot(self):
        img = self._grab_region()
        if img:
            QApplication.clipboard().setImage(img)

    def _save_screenshot(self):
        img = self._grab_region()
        if not img:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Screenshot", os.path.expanduser("~/Desktop/screenshot.png"),
            "PNG (*.png);;JPEG (*.jpg);;BMP (*.bmp)",
        )
        if path:
            img.save(path)

    # ----------------------------------------------------------- clipboard

    def _copy(self, text: str):
        if text:
            QApplication.clipboard().setText(text)

    def _show_context_menu(self, pos):
        menu = QMenu(self)
        menu.setStyleSheet(CONTEXT_MENU_STYLE)
        menu.addAction("Copy Korean", lambda: self._copy(self._ko_text))
        menu.addAction("Copy English", lambda: self._copy(self._en_text))
        menu.addAction("Copy Both",
                        lambda: self._copy(f"{self._ko_text}\n{self._en_text}"))
        menu.addSeparator()
        menu.addAction("Copy Screenshot", self._copy_screenshot)
        menu.addAction("Save Screenshot...", self._save_screenshot)
        menu.exec_(self._panel.mapToGlobal(pos))

    # ----------------------------------------------------------- internals

    def _panel_y(self) -> int:
        """Y offset of the panel within the widget."""
        if self._panel_below:
            return self.height() - PANEL_H
        return 0

    def _sync_panel(self):
        self._panel.setGeometry(0, self._panel_y(), self.width(), PANEL_H)
        # Update border radius based on position
        if self._panel_below:
            self._panel.setStyleSheet(_PANEL_BG_BOTTOM)
        else:
            self._panel.setStyleSheet(_PANEL_BG)

    def _emit_region(self):
        self.region_changed.emit(*self.get_capture_rect())

    def _close(self):
        self.hide()
        self.closed.emit()

    def _on_resnip(self):
        self.hide()
        self.resnip_requested.emit()

    # --------------------------------------------------------------- paint

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Capture region rect
        if self._panel_below:
            cr = QRect(0, 0, self.width(), self.height() - PANEL_H)
        else:
            cr = QRect(0, PANEL_H, self.width(), self.height() - PANEL_H)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 120, 255, 10)))
        painter.drawRect(cr)

        pen = QPen(QColor(0, 120, 255, 180), 2, Qt.SolidLine)
        painter.setPen(pen)
        painter.drawRect(cr.adjusted(1, 0, -1, -1))

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 120, 255)))
        hs = 8
        for cx, cy in [
            (cr.left(), cr.top()), (cr.right() - hs, cr.top()),
            (cr.left(), cr.bottom() - hs), (cr.right() - hs, cr.bottom() - hs),
        ]:
            painter.drawRect(cx, cy, hs, hs)

        painter.end()

    # ------------------------------------------------------ edge detection

    def _in_capture_zone(self, pos: QPoint) -> bool:
        py = self._panel_y()
        if self._panel_below:
            return pos.y() < py
        return pos.y() > py + PANEL_H

    def _in_header_zone(self, pos: QPoint) -> bool:
        py = self._panel_y()
        return py <= pos.y() <= py + HEADER_H

    def _hit_edge(self, pos: QPoint) -> set:
        edges = set()
        w, h = self.width(), self.height()
        if self._in_capture_zone(pos):
            if pos.x() <= EDGE:
                edges.add("left")
            if pos.x() >= w - EDGE:
                edges.add("right")
            if self._panel_below:
                if pos.y() <= EDGE:
                    edges.add("top")
            else:
                if pos.y() >= h - EDGE:
                    edges.add("bottom")
        return edges

    def _edge_cursor(self, edges: set):
        if edges == {"left"} or edges == {"right"}:
            return Qt.SizeHorCursor
        if edges == {"bottom"} or edges == {"top"}:
            return Qt.SizeVerCursor
        if ("bottom" in edges and "left" in edges) or ("top" in edges and "right" in edges):
            return Qt.SizeBDiagCursor
        if ("bottom" in edges and "right" in edges) or ("top" in edges and "left" in edges):
            return Qt.SizeFDiagCursor
        return None

    # -------------------------------------------------------- mouse events

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self._show_context_menu(event.pos())
            return
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            edges = self._hit_edge(pos)
            if edges:
                self._resize_edge = edges
                self._drag_pos = event.globalPos()
            elif self._in_header_zone(pos):
                # Only header is draggable — not the text area
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
                self._resize_edge = None
            else:
                self._drag_pos = None
                self._resize_edge = None

    def mouseMoveEvent(self, event):
        pos = event.pos()
        if not self._drag_pos and not self._resize_edge:
            edges = self._hit_edge(pos)
            c = self._edge_cursor(edges)
            if c:
                self.setCursor(c)
            elif self._in_header_zone(pos):
                self.setCursor(Qt.SizeAllCursor)
            else:
                # Default arrow — let child widgets handle their own cursor
                self.unsetCursor()

        if event.buttons() & Qt.LeftButton:
            if self._resize_edge and self._drag_pos:
                delta = event.globalPos() - self._drag_pos
                self._drag_pos = event.globalPos()
                geo = self.geometry()
                if "right" in self._resize_edge:
                    geo.setWidth(max(self.MIN_W, geo.width() + delta.x()))
                if "left" in self._resize_edge:
                    nw = geo.width() - delta.x()
                    if nw >= self.MIN_W:
                        geo.setLeft(geo.left() + delta.x())
                if "bottom" in self._resize_edge:
                    nh = geo.height() + delta.y()
                    if nh >= PANEL_H + self.MIN_CAPTURE_H:
                        geo.setHeight(nh)
                if "top" in self._resize_edge:
                    nh = geo.height() - delta.y()
                    if nh >= PANEL_H + self.MIN_CAPTURE_H:
                        geo.setTop(geo.top() + delta.y())
                self.setGeometry(geo)
                self._sync_panel()
                self.update()
            elif self._drag_pos is not None and self._resize_edge is None:
                self.move(event.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self._drag_pos is not None:
                self._emit_region()
            self._drag_pos = None
            self._resize_edge = None

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self._close()

    def resizeEvent(self, event):
        self._sync_panel()
        super().resizeEvent(event)
