"""
KIIP Snipping Tool - Korean-to-English OCR & Text Translator
Created by Ashok

Captures screen regions via OCR, translates Korean to English,
and displays results in an OCR panel + web history.

Hotkeys:
    F10           - Show/Hide toolbar
    F9            - Select screen region for OCR translation (Snip)
"""

import sys
import signal
import logging
import webbrowser

# CRITICAL: Import torch BEFORE PyQt5 on Windows.
# PyQt5 modifies DLL search paths which breaks torch's c10.dll loading.
import torch  # noqa: F401
import ctranslate2  # noqa: F401

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from config import Config
from pipeline.coordinator import PipelineCoordinator
from ui.overlay import TranslatorOverlay
from ui.region_selector import RegionSelector
from ui.ocr_overlay import OcrLivePanel
from utils.hotkeys import HotkeyManager
from utils.logger import setup_logging
from vocabulary.vocab_db import VocabularyDB
from flashcard.server import FlashcardServer

logger = logging.getLogger(__name__)


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("KIIP Snipping Tool")
    app.setQuitOnLastWindowClosed(True)

    config = Config()
    setup_logging(config)
    logger.info("KIIP Snipping Tool starting — Created by Ashok")

    pipeline = PipelineCoordinator(config)
    overlay = TranslatorOverlay(config)

    # Pipeline → toolbar status
    pipeline.status_changed.connect(overlay.on_status_changed)
    pipeline.error_occurred.connect(overlay.on_error)

    # ---- OCR: snip → live panel ----
    region_selector = RegionSelector()
    ocr_panel = OcrLivePanel()

    # Pipeline translations → OCR panel display
    pipeline.translation_ready.connect(ocr_panel.on_translation_ready)

    def start_ocr_selection():
        if pipeline.is_ocr_running:
            pipeline.stop_ocr()
            ocr_panel.hide()
        region_selector.start_selection()

    def on_region_selected(left, top, width, height):
        logger.info("OCR region: (%d, %d, %d, %d)", left, top, width, height)
        ocr_panel.show_at(left, top, width, height)
        pipeline.start_ocr(left, top, width, height)

    def on_ocr_region_changed(left, top, width, height):
        pipeline.update_ocr_region(left, top, width, height)

    def stop_ocr():
        pipeline.stop_ocr()
        ocr_panel.hide()

    region_selector.region_selected.connect(on_region_selected)
    ocr_panel.region_changed.connect(on_ocr_region_changed)
    ocr_panel.closed.connect(lambda: pipeline.stop_ocr())
    ocr_panel.resnip_requested.connect(start_ocr_selection)

    # Toolbar buttons → actions
    overlay.ocr_clicked.connect(start_ocr_selection)
    overlay.ocr_stop_clicked.connect(stop_ocr)

    # ---- Flashcard server + history ----
    vocab_db = VocabularyDB(db_path="models/vocabulary.db")
    flashcard_server = FlashcardServer(
        vocab_db, port=config.get("flashcard_port", 9274)
    )
    flashcard_server.start()

    # Cards button → open browser
    overlay.flashcard_clicked.connect(
        lambda: webbrowser.open(flashcard_server.url)
    )

    # History button → open browser at #history tab
    overlay.history_clicked.connect(
        lambda: webbrowser.open(flashcard_server.url + "#history")
    )

    # Pipeline translations → history store (for web history)
    def on_translation_for_history(result):
        flashcard_server.add_history(
            result.korean_text,
            result.english_text,
            result.word_info,
            result.timestamp,
        )

    pipeline.translation_ready.connect(on_translation_for_history)

    # Wire word pick from OCR popup → vocab DB
    ocr_panel._word_popup.pick_requested.connect(
        lambda lemma: vocab_db.set_picked_by_lemma(lemma)
    )

    # Hotkeys
    hotkeys = HotkeyManager(config)
    hotkeys.overlay_toggle_pressed.connect(overlay.toggle_visibility)
    hotkeys.ocr_pressed.connect(start_ocr_selection)
    hotkeys.start()

    overlay.show()
    logger.info("Ready. Press F9 to snip a region for OCR.")

    def cleanup():
        pipeline.stop()
        pipeline.stop_ocr()
        flashcard_server.stop()
        vocab_db.close()
        ocr_panel.hide()
        hotkeys.stop()

    app.aboutToQuit.connect(cleanup)
    signal.signal(signal.SIGINT, lambda *args: app.quit())

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
