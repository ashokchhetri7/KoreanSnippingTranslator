import logging

import numpy as np
from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)

# Common Whisper hallucination patterns for Korean
HALLUCINATION_PATTERNS = [
    "자막", "번역", "구독", "좋아요",
    "MBC", "KBS", "SBS",
    "시청해 주셔서 감사합니다",
    "시청해주셔서 감사합니다",
    "다음 영상에서 만나요",
    "구독과 좋아요",
    "감사합니다",  # Often hallucinated in isolation
]


class Transcriber:
    """Real-time Korean speech-to-text using faster-whisper."""

    def __init__(
        self,
        model_size="large-v3-turbo",
        device="cpu",
        compute_type="int8",
        language="ko",
        beam_size=3,
        download_root="models/whisper",
    ):
        logger.info("Loading Whisper model: %s (device=%s, compute=%s)...", model_size, device, compute_type)
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            download_root=download_root,
        )
        self.language = language
        self.beam_size = beam_size
        self.initial_prompt = "이것은 한국어 대화입니다."
        logger.info("Whisper model loaded")

    def transcribe_segment(self, audio_segment: np.ndarray) -> str:
        """
        Transcribe a speech segment (numpy float32 array, 16kHz mono).
        Returns Korean text.
        """
        segments, info = self.model.transcribe(
            audio_segment,
            language=self.language,
            beam_size=self.beam_size,
            best_of=1,
            initial_prompt=self.initial_prompt,
            condition_on_previous_text=True,
            vad_filter=False,
            without_timestamps=True,
        )

        text_parts = []
        for segment in segments:
            text = segment.text.strip()
            if text and not self._is_hallucination(text):
                text_parts.append(text)

        result = " ".join(text_parts)
        if result:
            logger.debug("Transcribed: %s", result)
        return result

    @staticmethod
    def _is_hallucination(text: str) -> bool:
        """Filter common Whisper hallucinations."""
        stripped = text.replace(" ", "")
        # Repeated characters
        if len(set(stripped)) <= 2 and len(stripped) > 5:
            return True
        # Very short text that's just punctuation
        if len(stripped) <= 1:
            return True
        # Known hallucination patterns
        for pattern in HALLUCINATION_PATTERNS:
            if text.strip() == pattern:
                return True
        return False
