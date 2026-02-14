import numpy as np
from threading import Lock


class RingBuffer:
    """Thread-safe ring buffer for audio samples."""

    def __init__(self, max_duration_s=30, sample_rate=16000):
        self.max_samples = max_duration_s * sample_rate
        self.buffer = np.zeros(self.max_samples, dtype=np.float32)
        self.write_pos = 0
        self.read_pos = 0
        self.lock = Lock()

    def write(self, data: np.ndarray):
        with self.lock:
            n = len(data)
            if n == 0:
                return
            if n >= self.max_samples:
                # Data larger than buffer, keep only the last max_samples
                self.buffer[:] = data[-self.max_samples:]
                self.write_pos = 0
                self.read_pos = 0
                return
            end_pos = self.write_pos + n
            if end_pos <= self.max_samples:
                self.buffer[self.write_pos:end_pos] = data
            else:
                first = self.max_samples - self.write_pos
                self.buffer[self.write_pos:] = data[:first]
                self.buffer[:n - first] = data[first:]
            self.write_pos = end_pos % self.max_samples

    def read_available(self) -> np.ndarray:
        with self.lock:
            if self.read_pos == self.write_pos:
                return np.array([], dtype=np.float32)
            if self.read_pos < self.write_pos:
                data = self.buffer[self.read_pos:self.write_pos].copy()
            else:
                data = np.concatenate([
                    self.buffer[self.read_pos:],
                    self.buffer[:self.write_pos],
                ])
            self.read_pos = self.write_pos
            return data

    def clear(self):
        with self.lock:
            self.write_pos = 0
            self.read_pos = 0
