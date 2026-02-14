import logging

logger = logging.getLogger(__name__)

# Content part-of-speech tags to keep for dictionary lookup
CONTENT_POS_TAGS = {
    # Okt tags
    "Noun", "Verb", "Adjective", "Adverb",
    # Mecab tags
    "NNG", "NNP", "NNB", "NR", "NP",  # Nouns
    "VV", "VA", "VX",                   # Verbs, Adjectives
    "MAG", "MAJ",                        # Adverbs
}


class KoreanSegmenter:
    """Segment Korean text into individual morphemes for dictionary lookup."""

    def __init__(self, analyzer="okt"):
        self.analyzer_name = analyzer
        logger.info("Loading Korean morphological analyzer: %s", analyzer)

        if analyzer == "mecab":
            from konlpy.tag import Mecab
            self.tagger = Mecab()
        else:
            from konlpy.tag import Okt
            self.tagger = Okt()

        logger.info("Morphological analyzer loaded")

    def segment(self, text: str) -> list[tuple[str, str]]:
        """Returns list of (word, pos_tag) tuples."""
        return self.tagger.pos(text)

    def extract_content_words(self, text: str) -> list[tuple[str, str]]:
        """Extract only content words (nouns, verbs, adjectives) for lookup."""
        morphemes = self.tagger.pos(text)
        return [(word, pos) for word, pos in morphemes if pos in CONTENT_POS_TAGS]

    def get_lemma(self, word: str, pos: str) -> str:
        """Get dictionary form of a word."""
        # Korean verbs/adjectives need 다 suffix for dictionary form
        if pos in ("Verb", "Adjective", "VV", "VA", "VX"):
            return word + "다"
        return word
