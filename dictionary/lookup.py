import logging
from functools import lru_cache

from dictionary.segmenter import KoreanSegmenter
from dictionary.dict_db import DictionaryDB

logger = logging.getLogger(__name__)


class WordLookup:
    """Combines segmentation and dictionary lookup for word meanings."""

    def __init__(self, segmenter: KoreanSegmenter, dictionary_db: DictionaryDB):
        self.segmenter = segmenter
        self.db = dictionary_db

    def analyze_sentence(self, korean_text: str) -> list[dict]:
        """
        Analyze a Korean sentence and return word-by-word information.
        Returns list of dicts with: surface, lemma, pos, definitions
        """
        content_words = self.segmenter.extract_content_words(korean_text)
        results = []

        seen = set()
        for word, pos in content_words:
            lemma = self.segmenter.get_lemma(word, pos)

            # Skip duplicates
            if lemma in seen:
                continue
            seen.add(lemma)

            definitions = self._lookup_cached(lemma)
            if not definitions:
                definitions = self._lookup_cached(word)

            results.append({
                "surface": word,
                "lemma": lemma,
                "pos": pos,
                "definitions": definitions,
            })

        return results

    @lru_cache(maxsize=1024)
    def _lookup_cached(self, word: str) -> tuple:
        """Cached dictionary lookup. Returns tuple for lru_cache compatibility."""
        results = self.db.lookup(word)
        return tuple(
            (r["korean"], r["english"], r.get("pos", ""))
            for r in results
        )

    def analyze_sentence_full(self, korean_text: str,
                              fallback_translator=None) -> list[dict]:
        """
        Analyze ALL morphemes (not just content words).
        Uses fallback_translator for words not found in kengdic.
        """
        all_morphemes = self.segmenter.segment(korean_text)
        results = []
        seen = set()

        for word, pos in all_morphemes:
            lemma = self.segmenter.get_lemma(word, pos)
            if lemma in seen:
                continue
            seen.add(lemma)

            definitions = self._lookup_cached(lemma)
            if not definitions:
                definitions = self._lookup_cached(word)

            # Fallback: translate individual word via MarianMT
            if not definitions and fallback_translator:
                try:
                    eng = fallback_translator.translate(word)
                    if eng and eng.strip() and eng.strip().lower() != word.lower():
                        definitions = ((word, eng.strip(), pos),)
                except Exception:
                    pass

            results.append({
                "surface": word,
                "lemma": lemma,
                "pos": pos,
                "definitions": definitions,
            })

        return results

    def lookup_word(self, korean_word: str) -> list[dict]:
        """Direct lookup of a single Korean word."""
        return self.db.lookup(korean_word)
