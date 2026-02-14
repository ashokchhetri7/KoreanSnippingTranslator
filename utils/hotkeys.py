import logging

import keyboard
from PyQt5.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)


class HotkeyManager(QObject):
    """Global hotkey registration using the keyboard library."""

    toggle_pressed = pyqtSignal()
    overlay_toggle_pressed = pyqtSignal()
    clear_pressed = pyqtSignal()
    ocr_pressed = pyqtSignal()

    def __init__(self, config):
        super().__init__()
        self.config = config

    def start(self):
        """Register global hotkeys."""
        toggle_key = self.config.get("hotkey_toggle", "ctrl+shift+t")
        overlay_key = self.config.get("hotkey_toggle_overlay", "F10")
        clear_key = self.config.get("hotkey_clear", "ctrl+shift+c")
        ocr_key = self.config.get("hotkey_ocr", "F9")

        keyboard.add_hotkey(toggle_key, lambda: self.toggle_pressed.emit())
        keyboard.add_hotkey(overlay_key, lambda: self.overlay_toggle_pressed.emit())
        keyboard.add_hotkey(clear_key, lambda: self.clear_pressed.emit())
        keyboard.add_hotkey(ocr_key, lambda: self.ocr_pressed.emit())

        logger.info(
            "Hotkeys registered: toggle=%s, overlay=%s, clear=%s, ocr=%s",
            toggle_key, overlay_key, clear_key, ocr_key,
        )

    def stop(self):
        keyboard.unhook_all()
        logger.info("Hotkeys unregistered")
