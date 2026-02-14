import logging

import mss
import numpy as np

logger = logging.getLogger(__name__)


class ScreenRegionCapture:
    """Captures a specific region of the screen repeatedly.

    Creates a fresh mss instance per capture to avoid thread-local
    storage issues (mss uses _thread._local internally).
    """

    def __init__(self):
        self.region = None  # {"left": ..., "top": ..., "width": ..., "height": ...}

    def set_region(self, left: int, top: int, width: int, height: int):
        self.region = {"left": left, "top": top, "width": width, "height": height}
        logger.info("Screen region set: %s", self.region)

    def capture(self) -> np.ndarray | None:
        """Capture the selected screen region. Returns BGR numpy array or None."""
        if self.region is None:
            return None
        try:
            with mss.mss() as sct:
                screenshot = sct.grab(self.region)
                # mss returns BGRA, convert to BGR numpy array for EasyOCR
                img = np.array(screenshot)[:, :, :3]  # Drop alpha channel
                return img
        except Exception as e:
            logger.error("Screen capture error: %s", e)
            return None

    def close(self):
        """Clean up (no persistent resources to release)."""
        self.region = None
