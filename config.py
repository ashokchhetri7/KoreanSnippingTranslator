import json
import os

DEFAULT_CONFIG = {
    # Audio
    "audio_sample_rate": 16000,
    "audio_chunk_ms": 30,

    # VAD
    "vad_threshold": 0.5,
    "vad_min_speech_ms": 500,
    "vad_max_speech_s": 15,
    "vad_min_silence_ms": 600,
    "vad_speech_pad_ms": 300,

    # STT (faster-whisper)
    "whisper_model": "large-v3-turbo",
    "whisper_device": "cpu",
    "whisper_compute_type": "int8",
    "whisper_beam_size": 3,
    "whisper_language": "ko",

    # Translation
    "translation_model_dir": "models/translation",
    "translation_device": "cpu",
    "translation_compute_type": "int8",

    # Korean NLP
    "morphological_analyzer": "okt",

    # UI
    "overlay_opacity": 0.85,
    "overlay_width": 650,
    "overlay_height": 450,
    "overlay_font_size_korean": 15,
    "overlay_font_size_english": 17,
    "max_history_entries": 50,
    "auto_scroll": True,

    # OCR
    "ocr_interval_s": 1.5,

    # Flashcards
    "flashcard_port": 9274,

    # Hotkeys
    "hotkey_toggle": "ctrl+shift+t",
    "hotkey_clear": "ctrl+shift+c",
    "hotkey_toggle_overlay": "F10",
    "hotkey_ocr": "F9",

    # Logging
    "log_level": "INFO",
    "log_file": "kiip_translator.log",
}


class Config:
    def __init__(self, config_path="config.json"):
        self.config_path = config_path
        self.data = DEFAULT_CONFIG.copy()
        self._load()

    def _load(self):
        if os.path.exists(self.config_path):
            with open(self.config_path, "r", encoding="utf-8") as f:
                user_config = json.load(f)
                self.data.update(user_config)

    def save(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
