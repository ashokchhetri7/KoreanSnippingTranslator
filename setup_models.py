"""
One-time setup script to download all required models.
Run this before using the translator for the first time.

Usage:
    python setup_models.py
"""

import os
import sys
import subprocess
import sqlite3
import csv
import urllib.request


def setup_whisper():
    """Download the faster-whisper model."""
    print("[1/4] Downloading Whisper model (large-v3-turbo)...")
    print("       This will download ~1.5GB on first run.")
    from faster_whisper import WhisperModel

    model = WhisperModel(
        "large-v3-turbo",
        device="cpu",
        compute_type="int8",
        download_root="models/whisper",
    )
    del model
    print("       Whisper model ready.")


def setup_translation():
    """Download and convert the Helsinki-NLP translation model to CTranslate2."""
    print("[2/4] Downloading and converting translation model...")
    print("       (Helsinki-NLP/opus-mt-ko-en)")

    output_dir = "models/translation"
    if os.path.exists(os.path.join(output_dir, "model.bin")):
        print("       Translation model already exists, skipping.")
        return

    os.makedirs(output_dir, exist_ok=True)

    subprocess.run(
        [
            sys.executable, "-m", "ctranslate2.converters.transformers",
            "--model", "Helsinki-NLP/opus-mt-ko-en",
            "--output_dir", output_dir,
            "--quantization", "int8",
            "--force",
        ],
        check=True,
    )
    print("       Translation model ready.")


def setup_vad():
    """Download Silero VAD model."""
    print("[3/4] Downloading Silero VAD model...")
    import torch

    torch.hub.load("snakers4/silero-vad", "silero_vad", trust_repo=True)
    print("       Silero VAD ready.")


def setup_dictionary():
    """Download kengdic and create SQLite database."""
    print("[4/4] Setting up Korean-English dictionary...")

    os.makedirs("models/dictionary", exist_ok=True)

    db_path = "models/dictionary/kengdic.db"
    if os.path.exists(db_path):
        print("       Dictionary already exists, skipping.")
        return

    tsv_url = "https://raw.githubusercontent.com/garfieldnate/kengdic/master/kengdic.tsv"
    tsv_path = "models/dictionary/kengdic.tsv"

    print("       Downloading kengdic...")
    urllib.request.urlretrieve(tsv_url, tsv_path)

    print("       Building SQLite database...")
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            korean TEXT NOT NULL,
            english TEXT,
            pos TEXT,
            hanja TEXT
        )
    """)

    # File columns: id, surface, hanja, gloss, level, created, source
    count = 0
    with open(tsv_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader, None)  # Skip header row
        for row in reader:
            if len(row) >= 4:
                korean = row[1].strip()   # surface
                hanja = row[2].strip()    # hanja
                english = row[3].strip()  # gloss
                if korean and english:
                    conn.execute(
                        "INSERT INTO entries (korean, english, pos, hanja) VALUES (?, ?, ?, ?)",
                        (korean, english, "", hanja),
                    )
                    count += 1

    conn.execute("CREATE INDEX IF NOT EXISTS idx_korean ON entries(korean)")
    conn.commit()
    conn.close()

    print(f"       Dictionary ready ({count} entries).")

    # Clean up TSV
    if os.path.exists(tsv_path):
        os.remove(tsv_path)


def check_java():
    """Check if Java is available for KoNLPy."""
    try:
        result = subprocess.run(
            ["java", "-version"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0:
            print("       Java found (required for KoNLPy).")
            return True
    except Exception:
        pass
    print("  [!] Java not found. Install JDK 8+ for Korean word segmentation.")
    print("       Download: https://adoptium.net/")
    return False


def main():
    print("=" * 55)
    print("  KIIP Translator - Model Setup")
    print("=" * 55)
    print()
    print("This will download ~3-4GB of models.")
    print()

    try:
        setup_whisper()
        print()
        setup_translation()
        print()
        setup_vad()
        print()
        setup_dictionary()
        print()
        check_java()
    except Exception as e:
        print(f"\n[ERROR] Setup failed: {e}")
        print("Please check your internet connection and try again.")
        sys.exit(1)

    print()
    print("=" * 55)
    print("  Setup complete!")
    print()
    print("  Run: python main.py")
    print("=" * 55)


if __name__ == "__main__":
    main()
