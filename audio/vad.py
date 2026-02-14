import logging

import numpy as np
import torch

logger = logging.getLogger(__name__)


class VADProcessor:
    """Silero VAD-based speech activity detector and chunk assembler."""

    def __init__(
        self,
        sample_rate=16000,
        threshold=0.5,
        min_speech_duration_ms=500,
        max_speech_duration_s=15,
        min_silence_duration_ms=600,
        speech_pad_ms=300,
    ):
        self.sample_rate = sample_rate
        self.threshold = threshold
        self.min_speech_samples = int(min_speech_duration_ms * sample_rate / 1000)
        self.max_speech_samples = int(max_speech_duration_s * sample_rate)
        self.min_silence_samples = int(min_silence_duration_ms * sample_rate / 1000)
        self.speech_pad_samples = int(speech_pad_ms * sample_rate / 1000)

        # Load Silero VAD
        logger.info("Loading Silero VAD model...")
        self.model, _ = torch.hub.load(
            "snakers4/silero-vad", "silero_vad", trust_repo=True
        )
        self.model.eval()
        logger.info("Silero VAD loaded")

        # State
        self._speech_buffer: list[np.ndarray] = []
        self._silence_counter = 0
        self._is_speaking = False
        self._pre_speech_buffer: list[np.ndarray] = []

    def reset(self):
        """Reset VAD state."""
        self._speech_buffer.clear()
        self._silence_counter = 0
        self._is_speaking = False
        self._pre_speech_buffer.clear()
        self.model.reset_states()

    def process_chunk(self, audio_chunk: np.ndarray) -> np.ndarray | None:
        """
        Process a small audio chunk through VAD.
        Returns a complete speech segment when speech ends, or None if still accumulating.
        The audio_chunk should be 16kHz mono float32.
        """
        # Silero VAD expects chunks of 512 samples at 16kHz
        tensor = torch.from_numpy(audio_chunk).float()
        try:
            confidence = self.model(tensor, self.sample_rate).item()
        except Exception:
            # If chunk size is wrong, try padding/trimming to 512
            if len(audio_chunk) < 512:
                padded = np.zeros(512, dtype=np.float32)
                padded[: len(audio_chunk)] = audio_chunk
                tensor = torch.from_numpy(padded).float()
            else:
                tensor = torch.from_numpy(audio_chunk[:512]).float()
            confidence = self.model(tensor, self.sample_rate).item()

        if confidence > self.threshold:
            # Speech detected
            if not self._is_speaking:
                # Speech just started - include pre-speech padding
                self._is_speaking = True
                if self._pre_speech_buffer:
                    self._speech_buffer.extend(self._pre_speech_buffer)
                    self._pre_speech_buffer.clear()
            self._silence_counter = 0
            self._speech_buffer.append(audio_chunk)
        else:
            if self._is_speaking:
                # We were speaking, now silence
                self._silence_counter += len(audio_chunk)
                self._speech_buffer.append(audio_chunk)  # Include trailing silence

                if self._silence_counter >= self.min_silence_samples:
                    return self._flush_segment()
            else:
                # Maintain a small pre-speech buffer for padding
                self._pre_speech_buffer.append(audio_chunk)
                # Keep only the last speech_pad_ms of pre-speech
                total = sum(len(c) for c in self._pre_speech_buffer)
                while total > self.speech_pad_samples and len(self._pre_speech_buffer) > 1:
                    removed = self._pre_speech_buffer.pop(0)
                    total -= len(removed)

        # Force flush if segment is too long
        total_samples = sum(len(c) for c in self._speech_buffer)
        if total_samples >= self.max_speech_samples:
            return self._flush_segment()

        return None

    def _flush_segment(self) -> np.ndarray | None:
        """Flush accumulated speech into a single segment."""
        if not self._speech_buffer:
            return None

        segment = np.concatenate(self._speech_buffer)
        self._speech_buffer.clear()
        self._is_speaking = False
        self._silence_counter = 0

        if len(segment) < self.min_speech_samples:
            return None  # Too short, discard

        logger.debug("Speech segment: %.2f seconds", len(segment) / self.sample_rate)
        return segment
