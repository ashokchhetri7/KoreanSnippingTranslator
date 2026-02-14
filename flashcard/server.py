"""Lightweight HTTP server for the flashcard SPA. Uses only stdlib."""

import json
import logging
import threading
import time as _time
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "templates"


class HistoryStore:
    """Thread-safe in-memory translation history with 24-hour auto-expiry."""

    MAX_AGE_S = 86400  # 24 hours

    def __init__(self):
        self._entries = []
        self._lock = threading.Lock()

    def add(self, korean: str, english: str, word_info: list, timestamp: float):
        # Make word_info JSON-safe (tuples → lists)
        safe_info = []
        for w in (word_info or [])[:6]:
            safe_w = dict(w)
            if "definitions" in safe_w:
                safe_w["definitions"] = [
                    list(d) if isinstance(d, tuple) else d
                    for d in safe_w["definitions"]
                ]
            safe_info.append(safe_w)

        entry = {
            "korean": korean,
            "english": english,
            "word_info": safe_info,
            "timestamp": timestamp,
        }
        with self._lock:
            self._entries.append(entry)
            self._prune()

    def get_all(self) -> list:
        with self._lock:
            self._prune()
            return list(reversed(self._entries))  # newest first

    def clear(self):
        with self._lock:
            self._entries.clear()

    def _prune(self):
        cutoff = _time.time() - self.MAX_AGE_S
        self._entries = [e for e in self._entries if e["timestamp"] >= cutoff]


class FlashcardHandler(BaseHTTPRequestHandler):
    """Serves the flashcard HTML and handles REST API calls."""

    vocab_db = None  # set by FlashcardServer before starting
    history_store = None  # set by FlashcardServer before starting

    def log_message(self, fmt, *args):
        logger.debug("Flashcard HTTP: %s", fmt % args)

    # ---------------------------------------------------------------- routing

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path in ("/", "/index.html"):
            self._serve_file("index.html", "text/html")
        elif path == "/api/cards":
            self._handle_get_cards(params)
        elif path == "/api/stats":
            self._handle_get_stats()
        elif path == "/api/words":
            self._handle_get_words(params)
        elif path == "/api/history":
            self._handle_get_history()
        else:
            self._respond(404, {"error": "Not found"})

    def do_POST(self):
        body = self._read_body()
        if self.path == "/api/review":
            self._handle_post_review(body)
        elif self.path == "/api/pick":
            self._handle_post_pick(body)
        elif self.path == "/api/ignore":
            self._handle_post_ignore(body)
        elif self.path == "/api/reset":
            self._handle_post_reset()
        elif self.path == "/api/history/clear":
            self._handle_post_history_clear()
        else:
            self._respond(404, {"error": "Not found"})

    # ---------------------------------------------------------------- handlers

    def _handle_get_cards(self, params):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        mode = params.get("mode", ["review"])[0]
        limit = int(params.get("limit", ["20"])[0])

        if mode == "review":
            cards = db.get_review_queue(limit)
        elif mode == "new":
            cards = db.get_new_words(limit)
        elif mode == "picked":
            cards = db.get_picked_words(limit)
        else:
            cards = db.get_review_queue(limit)

        stats = db.get_stats()
        self._respond(200, {"cards": cards, "counts": stats})

    def _handle_get_stats(self):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        self._respond(200, db.get_stats())

    def _handle_get_words(self, params):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        query = params.get("q", [""])[0]
        page = int(params.get("page", ["1"])[0])
        self._respond(200, db.search_words(query, page))

    def _handle_post_review(self, body):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        word_id = body.get("word_id")
        rating = body.get("rating")
        if not word_id or not rating:
            self._respond(400, {"error": "word_id and rating required"})
            return
        result = db.record_review(int(word_id), int(rating))
        if result:
            self._respond(200, {"ok": True, **result})
        else:
            self._respond(404, {"error": "Word not found"})

    def _handle_post_pick(self, body):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        word_id = body.get("word_id")
        picked = body.get("picked", True)
        db.set_picked(int(word_id), bool(picked))
        self._respond(200, {"ok": True})

    def _handle_post_ignore(self, body):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        word_id = body.get("word_id")
        ignored = body.get("ignored", True)
        db.set_ignored(int(word_id), bool(ignored))
        self._respond(200, {"ok": True})

    def _handle_post_reset(self):
        db = self.vocab_db
        if not db:
            self._respond(500, {"error": "DB not available"})
            return
        db.reset_all()
        self._respond(200, {"ok": True})

    def _handle_get_history(self):
        store = self.history_store
        if not store:
            self._respond(200, {"entries": []})
            return
        self._respond(200, {"entries": store.get_all()})

    def _handle_post_history_clear(self):
        store = self.history_store
        if store:
            store.clear()
        self._respond(200, {"ok": True})

    # ---------------------------------------------------------------- helpers

    def _serve_file(self, filename, content_type):
        filepath = TEMPLATES_DIR / filename
        if not filepath.exists():
            self._respond(404, {"error": "File not found"})
            return
        data = filepath.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}

    def _respond(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


class FlashcardServer:
    """Manages the flashcard HTTP server lifecycle."""

    def __init__(self, vocab_db, port=9274):
        self.vocab_db = vocab_db
        self.port = port
        self.history_store = HistoryStore()
        self._server = None
        self._thread = None

    def start(self):
        FlashcardHandler.vocab_db = self.vocab_db
        FlashcardHandler.history_store = self.history_store

        # Try a few ports in case default is busy
        for offset in range(10):
            port = self.port + offset
            try:
                self._server = HTTPServer(("127.0.0.1", port), FlashcardHandler)
                self.port = port
                break
            except OSError:
                continue
        else:
            logger.error("Could not start flashcard server on any port")
            return

        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True, name="FlashcardHTTP"
        )
        self._thread.start()
        logger.info("Flashcard server started at http://127.0.0.1:%d/", self.port)

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server = None
        self._thread = None

    def add_history(self, korean, english, word_info, timestamp):
        """Public API for adding translation results to history."""
        self.history_store.add(korean, english, word_info, timestamp)

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/"
