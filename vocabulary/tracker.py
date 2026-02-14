"""Automatically records encountered words into the vocabulary database."""

import json
import logging

from vocabulary.vocab_db import VocabularyDB

logger = logging.getLogger(__name__)


class WordTracker:
    def __init__(self, vocab_db: VocabularyDB):
        self.db = vocab_db

    def record_words(self, word_info_list: list[dict], source_sentence: str = ""):
        """
        Record all words from a translation result into the vocabulary DB.
        word_info_list: list of dicts from WordLookup.analyze_sentence_full()
        """
        for w in word_info_list:
            defs = w.get("definitions", []) or []
            definition = ""
            if defs:
                d = defs[0]
                if isinstance(d, (tuple, list)):
                    definition = d[1] if len(d) > 1 else str(d[0])
                elif isinstance(d, dict):
                    definition = d.get("english", "")

            try:
                self.db.upsert_word(
                    surface=w.get("surface", ""),
                    lemma=w.get("lemma", w.get("surface", "")),
                    pos=w.get("pos", ""),
                    definition=definition,
                    definitions_json=json.dumps(list(defs)),
                    source_text=source_sentence,
                )
            except Exception as e:
                logger.debug("Failed to record word %s: %s", w.get("surface"), e)
