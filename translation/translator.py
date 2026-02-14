import logging

import ctranslate2
from transformers import MarianTokenizer

logger = logging.getLogger(__name__)

HF_MODEL_NAME = "Helsinki-NLP/opus-mt-ko-en"


class Translator:
    """Korean-to-English translation using MarianMT via CTranslate2."""

    def __init__(self, model_dir="models/translation", device="cpu", compute_type="int8"):
        logger.info("Loading translation model from %s...", model_dir)

        self.translator = ctranslate2.Translator(
            model_dir,
            device=device,
            compute_type=compute_type,
            inter_threads=2,
            intra_threads=4,
        )

        # Use HuggingFace tokenizer - handles MarianMT tokenization correctly
        logger.info("Loading tokenizer for %s...", HF_MODEL_NAME)
        self.tokenizer = MarianTokenizer.from_pretrained(HF_MODEL_NAME)

        logger.info("Translation model loaded")

    def translate(self, korean_text: str) -> str:
        """Translate Korean text to English."""
        if not korean_text.strip():
            return ""

        # Tokenize using HuggingFace tokenizer (with </s> end token)
        token_ids = self.tokenizer.encode(korean_text, add_special_tokens=True)
        tokens = self.tokenizer.convert_ids_to_tokens(token_ids)

        results = self.translator.translate_batch(
            [tokens],
            beam_size=4,
            max_decoding_length=128,
            no_repeat_ngram_size=3,
            repetition_penalty=1.2,
            return_scores=False,
        )

        target_tokens = results[0].hypotheses[0]
        target_ids = self.tokenizer.convert_tokens_to_ids(target_tokens)
        english_text = self.tokenizer.decode(target_ids, skip_special_tokens=True)

        logger.debug("Translated: %s -> %s", korean_text, english_text)
        return english_text

    def translate_batch(self, korean_texts: list[str]) -> list[str]:
        """Translate multiple Korean texts in a batch."""
        if not korean_texts:
            return []

        source_batch = [
            self.tokenizer.convert_ids_to_tokens(
                self.tokenizer.encode(text, add_special_tokens=True)
            )
            for text in korean_texts
        ]

        results = self.translator.translate_batch(
            source_batch,
            beam_size=4,
            max_decoding_length=128,
            no_repeat_ngram_size=3,
            repetition_penalty=1.2,
        )

        translations = []
        for r in results:
            target_ids = self.tokenizer.convert_tokens_to_ids(r.hypotheses[0])
            translations.append(self.tokenizer.decode(target_ids, skip_special_tokens=True))

        return translations
