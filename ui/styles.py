"""QSS Stylesheets for the translator overlay."""

OVERLAY_STYLE = """
QWidget#centralWidget {
    background-color: rgba(22, 22, 32, 220);
    border-radius: 12px;
    border: 1px solid rgba(100, 100, 140, 60);
}
"""

TITLE_BAR_STYLE = """
QWidget#titleBar {
    background-color: rgba(36, 36, 50, 230);
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    border-bottom: 1px solid rgba(100, 100, 140, 50);
}
"""

STATUS_LABEL_STYLE = """
QLabel#statusLabel {
    color: #AAAACC;
    font-size: 11px;
    padding: 2px 6px;
}
"""

TITLE_LABEL_STYLE = """
QLabel#titleLabel {
    color: #CCCCEE;
    font-size: 12px;
    font-weight: bold;
    padding: 2px 6px;
}
"""

# --- Current (live) translation area ---

CURRENT_PANEL_STYLE = """
QWidget#currentPanel {
    background-color: rgba(30, 30, 48, 180);
    border-radius: 8px;
    border: 1px solid rgba(80, 80, 130, 50);
}
"""

CURRENT_KOREAN_STYLE = """
QLabel#currentKorean {
    color: #FFD700;
    font-size: 15px;
    font-family: 'Malgun Gothic', 'NanumGothic', sans-serif;
    padding: 2px 0px;
    background: transparent;
}
"""

CURRENT_ENGLISH_STYLE = """
QLabel#currentEnglish {
    color: #FFFFFF;
    font-size: 17px;
    font-weight: bold;
    padding: 2px 0px;
    background: transparent;
}
"""

# --- History ---

HISTORY_SCROLL_STYLE = """
QScrollArea {
    border: none;
    background: transparent;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QScrollBar:vertical {
    background: rgba(40, 40, 55, 80);
    width: 6px;
    border-radius: 3px;
    margin: 2px 0px;
}
QScrollBar::handle:vertical {
    background: rgba(120, 120, 160, 130);
    border-radius: 3px;
    min-height: 24px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""

HISTORY_ENTRY_STYLE = """
QWidget#historyEntry {
    background-color: rgba(32, 32, 48, 160);
    border-radius: 8px;
}
QWidget#historyEntry:hover {
    background-color: rgba(40, 40, 60, 200);
}
"""

# --- Popups ---

WORD_POPUP_STYLE = """
QFrame#wordPopup {
    background-color: rgba(30, 30, 55, 248);
    border: 1px solid rgba(100, 120, 200, 120);
    border-radius: 10px;
    padding: 10px;
}
"""

CONTEXT_MENU_STYLE = """
QMenu {
    background-color: rgba(30, 30, 50, 240);
    border: 1px solid rgba(100, 100, 150, 100);
    border-radius: 6px;
    padding: 4px 0px;
    color: #DDDDEE;
    font-size: 12px;
}
QMenu::item {
    padding: 6px 24px 6px 16px;
}
QMenu::item:selected {
    background-color: rgba(70, 70, 120, 200);
}
QMenu::separator {
    height: 1px;
    background: rgba(100, 100, 140, 80);
    margin: 4px 8px;
}
"""

# --- Buttons ---

CONTROL_BUTTON_STYLE = """
QPushButton {
    background-color: rgba(55, 55, 85, 180);
    color: #CCCCEE;
    border: 1px solid rgba(90, 90, 130, 70);
    border-radius: 4px;
    padding: 3px 10px;
    font-size: 11px;
}
QPushButton:hover {
    background-color: rgba(75, 75, 115, 210);
    border: 1px solid rgba(110, 110, 160, 100);
}
QPushButton:pressed {
    background-color: rgba(45, 45, 75, 210);
}
"""

ICON_BUTTON_STYLE = """
QPushButton {
    background: transparent;
    color: #8899BB;
    border: none;
    border-radius: 3px;
    padding: 2px;
    font-size: 13px;
}
QPushButton:hover {
    background-color: rgba(80, 80, 120, 100);
    color: #CCDDFF;
}
"""

COPY_BUTTON_STYLE = """
QPushButton {
    background: rgba(50, 50, 80, 120);
    color: #8899BB;
    border: 1px solid rgba(80, 80, 120, 60);
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 10px;
}
QPushButton:hover {
    background: rgba(70, 70, 110, 180);
    color: #BBCCEE;
    border: 1px solid rgba(100, 100, 150, 100);
}
"""

PIN_ACTIVE_STYLE = """
QPushButton {
    background: rgba(60, 80, 140, 150);
    color: #88BBFF;
    border: none;
    border-radius: 3px;
    padding: 2px 4px;
    font-size: 14px;
}
QPushButton:hover { background: rgba(70, 90, 160, 180); }
"""

PIN_INACTIVE_STYLE = """
QPushButton {
    background: transparent;
    color: #666688;
    border: none;
    border-radius: 3px;
    padding: 2px 4px;
    font-size: 14px;
}
QPushButton:hover { background: rgba(60, 60, 90, 100); color: #8899BB; }
"""

CLOSE_BUTTON_STYLE = """
QPushButton#closeBtn {
    background-color: transparent;
    color: #FF6666;
    border: none;
    font-size: 14px;
    font-weight: bold;
    padding: 2px 6px;
}
QPushButton#closeBtn:hover {
    background-color: rgba(255, 60, 60, 80);
    border-radius: 3px;
}
"""

MINIMIZE_BUTTON_STYLE = """
QPushButton#minBtn {
    background-color: transparent;
    color: #AAAACC;
    border: none;
    font-size: 14px;
    padding: 2px 6px;
}
QPushButton#minBtn:hover {
    background-color: rgba(100, 100, 140, 80);
    border-radius: 3px;
}
"""

# --- Compact toolbar ---

TOOLBAR_STYLE = """
QWidget#toolbarWidget {
    background-color: rgba(22, 22, 32, 230);
    border-radius: 10px;
    border: 1px solid rgba(100, 100, 140, 60);
}
"""

TOOLBAR_GRIP_STYLE = """
QLabel {
    color: #556677;
    font-size: 18px;
    background: transparent;
    padding: 0px 2px;
    letter-spacing: 2px;
}
QLabel:hover { color: #8899BB; }
"""

TOOLBAR_INPUT_STYLE = """
QLineEdit {
    background: rgba(30, 30, 48, 200);
    color: #FFD700;
    border: 1px solid rgba(80, 80, 130, 60);
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
    font-family: 'Malgun Gothic', 'NanumGothic', sans-serif;
}
QLineEdit:focus {
    border: 1px solid rgba(100, 120, 200, 120);
}
QLineEdit::placeholder { color: #556677; }
"""

TOOLBAR_BUTTON_STYLE = """
QPushButton {
    background: rgba(0, 120, 255, 80);
    color: #FFFFFF;
    border: 1px solid rgba(0, 120, 255, 120);
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton:hover { background: rgba(0, 120, 255, 140); }
"""

TOOLBAR_STOP_BUTTON_STYLE = """
QPushButton {
    background: rgba(200, 60, 60, 80);
    color: #FF8888;
    border: 1px solid rgba(200, 60, 60, 120);
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton:hover { background: rgba(200, 60, 60, 140); }
"""

TOOLBAR_CARDS_BUTTON_STYLE = """
QPushButton {
    background: rgba(55, 55, 85, 180);
    color: #FFD700;
    border: 1px solid rgba(255, 215, 0, 40);
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton:hover {
    background: rgba(75, 75, 115, 210);
    border: 1px solid rgba(255, 215, 0, 80);
}
"""

TOOLBAR_SMALL_BUTTON_STYLE = """
QPushButton {
    background: rgba(55, 55, 85, 140);
    color: #8899BB;
    border: 1px solid rgba(80, 80, 120, 50);
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 11px;
}
QPushButton:hover {
    background: rgba(75, 75, 115, 180);
    color: #BBCCEE;
    border: 1px solid rgba(100, 100, 150, 80);
}
"""

COMBO_STYLE = """
QComboBox {
    background-color: rgba(45, 45, 68, 200);
    color: #CCCCEE;
    border: 1px solid rgba(90, 90, 130, 70);
    border-radius: 4px;
    padding: 2px 6px;
    font-size: 11px;
    min-width: 120px;
}
QComboBox::drop-down {
    border: none;
    width: 18px;
}
QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #AAAACC;
}
QComboBox QAbstractItemView {
    background-color: rgba(35, 35, 55, 245);
    color: #CCCCEE;
    border: 1px solid rgba(100, 100, 140, 100);
    selection-background-color: rgba(70, 70, 120, 200);
    font-size: 11px;
}
"""

VAD_INDICATOR_ACTIVE = "color: #00FF88; font-size: 16px;"
VAD_INDICATOR_INACTIVE = "color: #555577; font-size: 16px;"
