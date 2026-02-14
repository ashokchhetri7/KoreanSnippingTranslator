"""SQLite-backed vocabulary database with SM-2 spaced repetition fields."""

import json
import logging
import sqlite3
from datetime import date, datetime

from vocabulary.sm2 import sm2_review

logger = logging.getLogger(__name__)


class VocabularyDB:
    def __init__(self, db_path="models/vocabulary.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()
        logger.info("Vocabulary DB loaded from %s", db_path)

    def _create_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS words (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                surface         TEXT NOT NULL,
                lemma           TEXT NOT NULL,
                pos             TEXT DEFAULT '',
                definition      TEXT DEFAULT '',
                definitions_json TEXT DEFAULT '[]',
                encounter_count INTEGER DEFAULT 1,
                first_seen      TEXT NOT NULL,
                last_seen       TEXT NOT NULL,
                source_text     TEXT DEFAULT '',
                is_picked       INTEGER DEFAULT 0,
                is_ignored      INTEGER DEFAULT 0,
                ease_factor     REAL    DEFAULT 2.5,
                interval_days   INTEGER DEFAULT 0,
                repetitions     INTEGER DEFAULT 0,
                next_review     TEXT    DEFAULT NULL,
                status          TEXT    DEFAULT 'new',
                UNIQUE(lemma, pos)
            );

            CREATE INDEX IF NOT EXISTS idx_words_lemma ON words(lemma);
            CREATE INDEX IF NOT EXISTS idx_words_next_review ON words(next_review);
            CREATE INDEX IF NOT EXISTS idx_words_status ON words(status);
            CREATE INDEX IF NOT EXISTS idx_words_is_picked ON words(is_picked);

            CREATE TABLE IF NOT EXISTS review_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                word_id     INTEGER NOT NULL REFERENCES words(id),
                reviewed_at TEXT NOT NULL,
                rating      INTEGER NOT NULL,
                old_interval INTEGER,
                new_interval INTEGER
            );

            CREATE INDEX IF NOT EXISTS idx_review_word_id ON review_history(word_id);
            CREATE INDEX IF NOT EXISTS idx_review_date ON review_history(reviewed_at);
        """)
        self.conn.commit()

    # ---------------------------------------------------------------- upsert

    def upsert_word(self, surface, lemma, pos, definition, definitions_json,
                    source_text=""):
        now = datetime.now().isoformat()
        try:
            self.conn.execute("""
                INSERT INTO words (surface, lemma, pos, definition, definitions_json,
                                   first_seen, last_seen, source_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(lemma, pos) DO UPDATE SET
                    encounter_count = encounter_count + 1,
                    last_seen = excluded.last_seen,
                    definition = CASE WHEN words.definition = '' THEN excluded.definition
                                      ELSE words.definition END,
                    definitions_json = CASE WHEN words.definitions_json = '[]'
                                            THEN excluded.definitions_json
                                            ELSE words.definitions_json END
            """, (surface, lemma, pos, definition, definitions_json,
                  now, now, source_text))
            self.conn.commit()
        except Exception as e:
            logger.warning("Vocab upsert failed for %s: %s", lemma, e)

    # ---------------------------------------------------------------- review

    def get_review_queue(self, limit=20):
        """Get words due for review today, prioritizing picked words."""
        today = date.today().isoformat()
        rows = self.conn.execute("""
            SELECT * FROM words
            WHERE next_review IS NOT NULL
              AND next_review <= ?
              AND is_ignored = 0
            ORDER BY is_picked DESC, next_review ASC
            LIMIT ?
        """, (today, limit)).fetchall()
        return [dict(r) for r in rows]

    def get_new_words(self, limit=10):
        """Get new words that haven't been reviewed yet."""
        rows = self.conn.execute("""
            SELECT * FROM words
            WHERE status = 'new' AND is_ignored = 0
            ORDER BY is_picked DESC, encounter_count DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]

    def get_picked_words(self, limit=30):
        """Get user-picked words."""
        rows = self.conn.execute("""
            SELECT * FROM words
            WHERE is_picked = 1 AND is_ignored = 0
            ORDER BY last_seen DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]

    def record_review(self, word_id, rating):
        """Apply SM-2 algorithm and record the review."""
        row = self.conn.execute(
            "SELECT ease_factor, interval_days, repetitions FROM words WHERE id = ?",
            (word_id,),
        ).fetchone()
        if not row:
            return None

        result = sm2_review(
            rating=rating,
            ease_factor=row["ease_factor"],
            interval=row["interval_days"],
            repetitions=row["repetitions"],
        )

        now = datetime.now().isoformat()
        self.conn.execute("""
            UPDATE words SET
                ease_factor = ?, interval_days = ?, repetitions = ?,
                next_review = ?, status = ?
            WHERE id = ?
        """, (result.ease_factor, result.interval, result.repetitions,
              result.next_review.isoformat(), result.status, word_id))

        self.conn.execute("""
            INSERT INTO review_history (word_id, reviewed_at, rating,
                                        old_interval, new_interval)
            VALUES (?, ?, ?, ?, ?)
        """, (word_id, now, rating, row["interval_days"], result.interval))

        self.conn.commit()
        return {
            "next_review": result.next_review.isoformat(),
            "interval": result.interval,
            "status": result.status,
        }

    # ---------------------------------------------------------------- pick / ignore

    def set_picked(self, word_id, picked=True):
        self.conn.execute(
            "UPDATE words SET is_picked = ? WHERE id = ?",
            (1 if picked else 0, word_id),
        )
        self.conn.commit()

    def set_picked_by_lemma(self, lemma):
        self.conn.execute(
            "UPDATE words SET is_picked = 1 WHERE lemma = ?", (lemma,)
        )
        self.conn.commit()

    def set_ignored(self, word_id, ignored=True):
        self.conn.execute(
            "UPDATE words SET is_ignored = ? WHERE id = ?",
            (1 if ignored else 0, word_id),
        )
        self.conn.commit()

    # ---------------------------------------------------------------- stats

    def get_stats(self):
        """Return aggregated statistics for the dashboard."""
        total = self.conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]

        status_counts = {}
        for row in self.conn.execute(
            "SELECT status, COUNT(*) as cnt FROM words GROUP BY status"
        ):
            status_counts[row["status"]] = row["cnt"]

        today = date.today().isoformat()
        reviews_today = self.conn.execute(
            "SELECT COUNT(*) FROM review_history WHERE reviewed_at >= ?",
            (today,),
        ).fetchone()[0]

        correct_today = self.conn.execute(
            "SELECT COUNT(*) FROM review_history WHERE reviewed_at >= ? AND rating >= 3",
            (today,),
        ).fetchone()[0]

        due_count = self.conn.execute(
            "SELECT COUNT(*) FROM words WHERE next_review IS NOT NULL AND next_review <= ?",
            (today,),
        ).fetchone()[0]

        picked_count = self.conn.execute(
            "SELECT COUNT(*) FROM words WHERE is_picked = 1"
        ).fetchone()[0]

        return {
            "total_words": total,
            "status_counts": status_counts,
            "reviews_today": reviews_today,
            "correct_today": correct_today,
            "accuracy_today": round(correct_today / reviews_today * 100) if reviews_today else 0,
            "due_count": due_count,
            "picked_count": picked_count,
        }

    # ---------------------------------------------------------------- search / browse

    def search_words(self, query="", page=1, per_page=50):
        """Search/browse vocabulary with pagination."""
        offset = (page - 1) * per_page
        if query:
            like = f"%{query}%"
            rows = self.conn.execute("""
                SELECT * FROM words
                WHERE lemma LIKE ? OR surface LIKE ? OR definition LIKE ?
                ORDER BY encounter_count DESC
                LIMIT ? OFFSET ?
            """, (like, like, like, per_page, offset)).fetchall()
            total = self.conn.execute("""
                SELECT COUNT(*) FROM words
                WHERE lemma LIKE ? OR surface LIKE ? OR definition LIKE ?
            """, (like, like, like)).fetchone()[0]
        else:
            rows = self.conn.execute("""
                SELECT * FROM words
                ORDER BY last_seen DESC
                LIMIT ? OFFSET ?
            """, (per_page, offset)).fetchall()
            total = self.conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]

        return {"words": [dict(r) for r in rows], "total": total}

    def get_word(self, word_id):
        row = self.conn.execute(
            "SELECT * FROM words WHERE id = ?", (word_id,)
        ).fetchone()
        return dict(row) if row else None

    # ---------------------------------------------------------------- reset

    def reset_all(self):
        """Delete all vocabulary and review history."""
        self.conn.execute("DELETE FROM review_history")
        self.conn.execute("DELETE FROM words")
        self.conn.commit()
        logger.info("Vocabulary database reset")

    # ---------------------------------------------------------------- cleanup

    def close(self):
        self.conn.close()
