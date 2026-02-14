import logging

import numpy as np

logger = logging.getLogger(__name__)


class OCREngine:
    """Korean text recognition using EasyOCR."""

    def __init__(self):
        self._reader = None

    def load(self):
        """Load EasyOCR model (lazy load - heavy)."""
        if self._reader is not None:
            return
        logger.info("Loading EasyOCR model (Korean)...")
        import easyocr
        self._reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
        logger.info("EasyOCR model loaded")

    def recognize(self, image: np.ndarray) -> str:
        """
        Run OCR on a BGR image array.
        Returns the extracted text as a single string.
        """
        if self._reader is None:
            self.load()

        results = self._reader.readtext(image)
        # results = [(bbox, text, confidence), ...]
        # Filter low confidence and join
        texts = []
        for _, text, conf in results:
            if conf > 0.3:
                texts.append(text)

        return " ".join(texts)
