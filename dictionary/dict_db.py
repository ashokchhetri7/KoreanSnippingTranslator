import logging
import sqlite3

logger = logging.getLogger(__name__)


class DictionaryDB:
    """SQLite-backed Korean-English dictionary using kengdic data."""

    def __init__(self, db_path="models/dictionary/kengdic.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._ensure_index()
        logger.info("Dictionary loaded from %s", db_path)

    def _ensure_index(self):
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_korean ON entries(korean)"
        )
        self.conn.commit()

    def lookup(self, korean_word: str) -> list[dict]:
        """Look up a Korean word. Returns list of definitions."""
        cursor = self.conn.execute(
            "SELECT korean, english, pos FROM entries WHERE korean = ?",
            (korean_word,),
        )
        results = [dict(row) for row in cursor.fetchall()]

        # If no exact match, try prefix match
        if not results:
            cursor = self.conn.execute(
                "SELECT korean, english, pos FROM entries WHERE korean LIKE ? LIMIT 5",
                (korean_word + "%",),
            )
            results = [dict(row) for row in cursor.fetchall()]

        return results

    def close(self):
        self.conn.close()
