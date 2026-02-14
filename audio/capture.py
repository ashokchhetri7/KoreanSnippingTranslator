import logging
import threading
from queue import Queue

import numpy as np
import pyaudiowpatch as pyaudio

logger = logging.getLogger(__name__)

TARGET_SAMPLE_RATE = 16000


class AudioDevice:
    """Represents an audio device."""

    def __init__(self, index, name, channels, sample_rate, is_loopback=False, is_input=False):
        self.index = index
        self.name = name
        self.channels = channels
        self.sample_rate = sample_rate
        self.is_loopback = is_loopback
        self.is_input = is_input

    @property
    def display_name(self):
        tag = "[Loopback]" if self.is_loopback else "[Mic]" if self.is_input else "[Output]"
        return f"{tag} {self.name}"

    def __repr__(self):
        return f"AudioDevice({self.index}, {self.display_name})"


def list_audio_devices() -> list[AudioDevice]:
    """List all available WASAPI audio input/loopback devices."""
    devices = []
    p = pyaudio.PyAudio()
    try:
        wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
        for i in range(p.get_device_count()):
            dev = p.get_device_info_by_index(i)
            if dev.get("hostApi") != wasapi_info["index"]:
                continue
            if dev["maxInputChannels"] <= 0:
                continue

            is_loopback = "loopback" in dev["name"].lower()
            devices.append(AudioDevice(
                index=dev["index"],
                name=dev["name"],
                channels=dev["maxInputChannels"],
                sample_rate=int(dev["defaultSampleRate"]),
                is_loopback=is_loopback,
                is_input=not is_loopback,
            ))
    finally:
        p.terminate()

    # Sort: loopback devices first, then mics
    devices.sort(key=lambda d: (not d.is_loopback, d.name))
    return devices


class AudioCapture:
    """Captures system audio output via WASAPI loopback or microphone input."""

    def __init__(self, target_sample_rate=TARGET_SAMPLE_RATE, chunk_duration_ms=30,
                 device_index=None):
        self.target_sample_rate = target_sample_rate
        self.chunk_duration_ms = chunk_duration_ms
        self.device_index = device_index  # None = auto-detect default loopback
        self.raw_queue: Queue[np.ndarray] = Queue(maxsize=200)
        self._running = False
        self._thread = None
        self._p = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True, name="AudioCapture")
        self._thread.start()
        logger.info("Audio capture started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        if self._p:
            self._p.terminate()
            self._p = None
        logger.info("Audio capture stopped")

    def _get_device(self, p: pyaudio.PyAudio):
        """Get the audio device to use for capture."""
        if self.device_index is not None:
            dev = p.get_device_info_by_index(self.device_index)
            logger.info("Using selected device [%d]: %s", self.device_index, dev["name"])
            return dev

        # Auto-detect: try default loopback first
        try:
            loopback = p.get_default_wasapi_loopback()
            logger.info(
                "Using default loopback: %s (rate=%d, channels=%d)",
                loopback["name"],
                int(loopback["defaultSampleRate"]),
                loopback["maxInputChannels"],
            )
            return loopback
        except Exception:
            logger.warning("Default loopback not found, scanning...")
            wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
            for i in range(p.get_device_count()):
                dev = p.get_device_info_by_index(i)
                if dev.get("hostApi") == wasapi_info["index"] and dev["maxInputChannels"] > 0:
                    if "loopback" in dev["name"].lower():
                        logger.info("Found loopback device: %s", dev["name"])
                        return dev
            raise RuntimeError("No WASAPI loopback device found")

    def _capture_loop(self):
        try:
            self._p = pyaudio.PyAudio()
            device = self._get_device(self._p)

            source_rate = int(device["defaultSampleRate"])
            source_channels = device["maxInputChannels"]
            chunk_size = int(source_rate * self.chunk_duration_ms / 1000)

            stream = self._p.open(
                format=pyaudio.paFloat32,
                channels=source_channels,
                rate=source_rate,
                input=True,
                input_device_index=device["index"],
                frames_per_buffer=chunk_size,
            )

            logger.info("Audio stream opened: rate=%d, channels=%d, chunk=%d",
                        source_rate, source_channels, chunk_size)

            need_resample = source_rate != self.target_sample_rate

            while self._running:
                try:
                    data = stream.read(chunk_size, exception_on_overflow=False)
                except Exception as e:
                    logger.error("Audio read error: %s", e)
                    continue

                audio_np = np.frombuffer(data, dtype=np.float32)

                # Stereo to mono
                if source_channels > 1:
                    audio_np = audio_np.reshape(-1, source_channels).mean(axis=1)

                # Resample to 16kHz
                if need_resample:
                    audio_np = self._resample(audio_np, source_rate, self.target_sample_rate)

                if not self.raw_queue.full():
                    self.raw_queue.put(audio_np)

            stream.stop_stream()
            stream.close()

        except Exception as e:
            logger.error("Audio capture error: %s", e)
        finally:
            if self._p:
                self._p.terminate()
                self._p = None

    @staticmethod
    def _resample(audio: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
        import resampy
        return resampy.resample(audio, source_rate, target_rate)
