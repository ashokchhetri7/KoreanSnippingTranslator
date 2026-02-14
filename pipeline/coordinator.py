import logging
import os
import threading
import time
from queue import Queue, Empty

from PyQt5.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)


class TranslationResult:
    """Data class for a completed translation."""

    def __init__(self, korean_text, english_text, word_info, timestamp):
        self.korean_text = korean_text
        self.english_text = english_text
        self.word_info = word_info
        self.timestamp = timestamp


class PipelineCoordinator(QObject):
    """Orchestrates audio-to-translation and OCR-to-translation pipelines."""

    translation_ready = pyqtSignal(object)
    status_changed = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    vad_activity = pyqtSignal(bool)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self._running = False
        self._threads: list[threading.Thread] = []
        self._device_index = None

        # Queues
        self.raw_audio_queue: Queue = Queue(maxsize=200)
        self.speech_segment_queue: Queue = Queue(maxsize=20)
        self.korean_text_queue: Queue = Queue(maxsize=50)

        # Components (initialized on start)
        self.audio_capture = None
        self.vad_processor = None
        self.transcriber = None
        self.translator = None
        self.word_lookup = None
        self.vocab_db = None
        self.word_tracker = None

        # OCR components
        self.screen_capture = None
        self.ocr_engine = None
        self._ocr_running = False
        self._ocr_region = None  # (left, top, width, height)
        self._ocr_thread = None
        self._last_ocr_text = ""

    # ---- Shared: Translation model init ----

    def _init_translator(self):
        """Initialize just the translator (shared between audio and OCR modes)."""
        from translation.translator import Translator
        from dictionary.segmenter import KoreanSegmenter
        from dictionary.dict_db import DictionaryDB
        from dictionary.lookup import WordLookup

        if self.translator is None:
            self.status_changed.emit("Loading translation model...")
            model_dir = self.config.get("translation_model_dir", "models/translation")
            self.translator = Translator(
                model_dir=model_dir,
                device=self.config.get("translation_device", "cpu"),
                compute_type=self.config.get("translation_compute_type", "int8"),
            )

        if self.word_lookup is None:
            db_path = "models/dictionary/kengdic.db"
            try:
                if os.path.exists(db_path):
                    segmenter = KoreanSegmenter(
                        analyzer=self.config.get("morphological_analyzer", "okt")
                    )
                    dict_db = DictionaryDB(db_path=db_path)
                    self.word_lookup = WordLookup(segmenter, dict_db)
            except Exception as e:
                logger.warning("Dictionary init failed: %s", e)
                self.word_lookup = None

        if self.vocab_db is None:
            try:
                from vocabulary.vocab_db import VocabularyDB
                from vocabulary.tracker import WordTracker
                self.vocab_db = VocabularyDB(db_path="models/vocabulary.db")
                self.word_tracker = WordTracker(self.vocab_db)
            except Exception as e:
                logger.warning("Vocabulary DB init failed: %s", e)
                self.vocab_db = None
                self.word_tracker = None

    def _translate_and_emit(self, korean_text: str):
        """Translate Korean text and emit the result signal."""
        english_text = self.translator.translate(korean_text)

        word_info = []
        if self.word_lookup:
            try:
                word_info = self.word_lookup.analyze_sentence_full(
                    korean_text, fallback_translator=self.translator
                )
            except Exception:
                try:
                    word_info = self.word_lookup.analyze_sentence(korean_text)
                except Exception:
                    pass

        # Auto-record encountered words
        if self.word_tracker and word_info:
            try:
                self.word_tracker.record_words(word_info, source_sentence=korean_text)
            except Exception as e:
                logger.debug("Word tracking failed: %s", e)

        result = TranslationResult(
            korean_text=korean_text,
            english_text=english_text,
            word_info=word_info,
            timestamp=time.time(),
        )
        self.translation_ready.emit(result)

    # ---- Manual text translation ----

    def translate_text(self, korean_text: str):
        """Translate arbitrary Korean text (from text input). Inits translator if needed."""
        thread = threading.Thread(
            target=self._do_translate_text, args=(korean_text,),
            daemon=True, name="TextTranslate",
        )
        thread.start()

    def _do_translate_text(self, korean_text: str):
        try:
            self._init_translator()
            self._translate_and_emit(korean_text)
        except Exception as e:
            self.error_occurred.emit(f"Translation failed: {e}")
            logger.error("Manual text translation error: %s", e)

    # ---- Audio pipeline ----

    def _init_audio_components(self):
        """Initialize audio pipeline components."""
        from audio.capture import AudioCapture
        from audio.vad import VADProcessor
        from stt.transcriber import Transcriber

        self.status_changed.emit("Loading audio capture...")
        self.audio_capture = AudioCapture(
            target_sample_rate=self.config.get("audio_sample_rate", 16000),
            chunk_duration_ms=self.config.get("audio_chunk_ms", 30),
            device_index=self._device_index,
        )
        self.audio_capture.raw_queue = self.raw_audio_queue

        self.status_changed.emit("Loading VAD model...")
        self.vad_processor = VADProcessor(
            sample_rate=self.config.get("audio_sample_rate", 16000),
            threshold=self.config.get("vad_threshold", 0.5),
            min_speech_duration_ms=self.config.get("vad_min_speech_ms", 500),
            max_speech_duration_s=self.config.get("vad_max_speech_s", 15),
            min_silence_duration_ms=self.config.get("vad_min_silence_ms", 600),
            speech_pad_ms=self.config.get("vad_speech_pad_ms", 300),
        )

        self.status_changed.emit("Loading Whisper model...")
        self.transcriber = Transcriber(
            model_size=self.config.get("whisper_model", "large-v3-turbo"),
            device=self.config.get("whisper_device", "cpu"),
            compute_type=self.config.get("whisper_compute_type", "int8"),
            language=self.config.get("whisper_language", "ko"),
            beam_size=self.config.get("whisper_beam_size", 3),
            download_root="models/whisper",
        )

        self._init_translator()

    def set_device(self, device_index):
        self._device_index = device_index

    def start(self):
        """Start the audio translation pipeline."""
        if self._running:
            return
        self._running = True
        init_thread = threading.Thread(target=self._init_and_run_audio, daemon=True, name="PipelineInit")
        init_thread.start()

    def _init_and_run_audio(self):
        try:
            self._init_audio_components()
        except Exception as e:
            self.error_occurred.emit(f"Init failed: {e}")
            self._running = False
            return

        self.audio_capture.start()

        threads = [
            threading.Thread(target=self._vad_loop, daemon=True, name="VAD"),
            threading.Thread(target=self._transcription_loop, daemon=True, name="STT"),
            threading.Thread(target=self._translation_loop, daemon=True, name="Translate"),
        ]
        for t in threads:
            t.start()
            self._threads.append(t)

        self.status_changed.emit("Running")
        logger.info("Audio pipeline started")

    def stop(self):
        """Stop the audio translation pipeline."""
        self._running = False
        if self.audio_capture:
            self.audio_capture.stop()
        if self.vad_processor:
            self.vad_processor.reset()
        for q in [self.raw_audio_queue, self.speech_segment_queue, self.korean_text_queue]:
            while not q.empty():
                try:
                    q.get_nowait()
                except Empty:
                    break
        self._threads.clear()
        self.status_changed.emit("Stopped")
        logger.info("Audio pipeline stopped")

    @property
    def is_running(self):
        return self._running

    def _vad_loop(self):
        while self._running:
            try:
                chunk = self.raw_audio_queue.get(timeout=0.1)
            except Empty:
                continue
            try:
                segment = self.vad_processor.process_chunk(chunk)
                if segment is not None:
                    self.vad_activity.emit(True)
                    self.speech_segment_queue.put(segment)
                else:
                    self.vad_activity.emit(False)
            except Exception as e:
                logger.error("VAD error: %s", e)

    def _transcription_loop(self):
        while self._running:
            try:
                segment = self.speech_segment_queue.get(timeout=0.5)
            except Empty:
                continue
            try:
                korean_text = self.transcriber.transcribe_segment(segment)
                if korean_text.strip():
                    self.korean_text_queue.put(korean_text)
            except Exception as e:
                logger.error("Transcription error: %s", e)

    def _translation_loop(self):
        while self._running:
            try:
                korean_text = self.korean_text_queue.get(timeout=0.5)
            except Empty:
                continue
            try:
                self._translate_and_emit(korean_text)
            except Exception as e:
                logger.error("Translation error: %s", e)

    # ---- OCR pipeline ----

    def update_ocr_region(self, left: int, top: int, width: int, height: int):
        """Update the capture region while OCR is running."""
        self._ocr_region = (left, top, width, height)
        if self.screen_capture:
            self.screen_capture.set_region(left, top, width, height)
        logger.debug("OCR region updated: (%d, %d, %d, %d)", left, top, width, height)

    def start_ocr(self, left: int, top: int, width: int, height: int):
        """Start the OCR translation pipeline for a screen region."""
        if self._ocr_running:
            self.stop_ocr()

        self._ocr_region = (left, top, width, height)
        self._ocr_running = True
        self._last_ocr_text = ""

        self._ocr_thread = threading.Thread(
            target=self._ocr_pipeline, daemon=True, name="OCRPipeline"
        )
        self._ocr_thread.start()

    def stop_ocr(self):
        """Stop the OCR pipeline. Safe to call even if OCR was never started."""
        if not self._ocr_running and self._ocr_thread is None:
            return
        self._ocr_running = False
        if self._ocr_thread:
            self._ocr_thread.join(timeout=3)
            self._ocr_thread = None
        if self.screen_capture:
            try:
                self.screen_capture.close()
            except Exception as e:
                logger.debug("Screen capture cleanup: %s", e)
            self.screen_capture = None
        self.status_changed.emit("OCR Stopped")
        logger.info("OCR pipeline stopped")

    @property
    def is_ocr_running(self):
        return self._ocr_running

    def _ocr_pipeline(self):
        """OCR pipeline: screenshot → OCR → translate, runs in a loop."""
        try:
            from ocr.screen_capture import ScreenRegionCapture
            from ocr.ocr_engine import OCREngine

            self.status_changed.emit("Loading OCR model...")
            self.screen_capture = ScreenRegionCapture()
            left, top, width, height = self._ocr_region
            self.screen_capture.set_region(left, top, width, height)

            self.ocr_engine = OCREngine()
            self.ocr_engine.load()

            self._init_translator()

            self.status_changed.emit("OCR Running")
            logger.info("OCR pipeline started for region (%d, %d, %d, %d)",
                        left, top, width, height)

            interval = self.config.get("ocr_interval_s", 2.0)

            while self._ocr_running:
                image = self.screen_capture.capture()
                if image is None:
                    time.sleep(0.5)
                    continue

                korean_text = self.ocr_engine.recognize(image).strip()

                if korean_text and korean_text != self._last_ocr_text:
                    self._last_ocr_text = korean_text
                    logger.debug("OCR text: %s", korean_text)
                    try:
                        self._translate_and_emit(korean_text)
                    except Exception as e:
                        logger.error("OCR translation error: %s", e)

                time.sleep(interval)

        except Exception as e:
            self.error_occurred.emit(f"OCR failed: {e}")
            logger.error("OCR pipeline error: %s", e)
        finally:
            self._ocr_running = False
