# KIIP Snipping Tool

**Korean-to-English OCR Screen Translator for Windows**
Created by Ashok

---

## What It Does

Select any region of your screen, and KIIP Snipping Tool will:
1. Capture the region with OCR (EasyOCR)
2. Translate Korean text to English (MarianMT, offline)
3. Show clickable Korean words with dictionary definitions
4. Let you copy/save screenshots and translations

Everything runs locally — no internet or API keys required.

---

## Installation on a New Computer

### Prerequisites

| Requirement | Download |
|-------------|----------|
| **Windows 10/11** | — |
| **Python 3.10+** | https://www.python.org/downloads/ |
| **Java Runtime** | https://adoptium.net/ |
| ~2 GB disk space | for ML models |

> When installing Python, **check "Add Python to PATH"** in the installer.

### Step 1 — Copy the project

Copy the entire `KIIP_Translator` folder to the new computer (USB drive, zip file, cloud, etc.)

### Step 2 — Install Python dependencies

Open a terminal (Command Prompt or PowerShell) in the project folder:

```
pip install -r requirements.txt
```

### Step 3 — Download ML models (first time only)

```
python setup_models.py
```

This downloads the Whisper, MarianMT, and VAD models (~2 GB). Only needed once.

### Step 4 — Run

```
python main.py
```

> **Or simply double-click `install.bat`** — it does Steps 2–3 automatically, then tells you to run `python main.py`.

---

## Hotkeys

| Key | Action |
|-----|--------|
| **F9** | OCR Snip — select a screen region |
| **F10** | Show/Hide the toolbar |

## Features

- **OCR Snip**: Drag to select any screen region for Korean OCR + translation
- **Screenshot**: Copy or save the captured region as an image
- **Flashcards**: Built-in spaced repetition vocabulary system
- **History**: Translation history in the web UI (auto-cleared after 24 hours)
- **Text Input**: Type Korean directly in the toolbar for instant translation
- **Word Lookup**: Click any Korean word to see dictionary definitions

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `python` not found | Reinstall Python with "Add to PATH" checked |
| `pip install` fails | Try `python -m pip install -r requirements.txt` |
| Java not found | Install from https://adoptium.net/ and restart terminal |
| F9 hotkey not working | Run as Administrator (right-click → Run as admin) |
| Black screen on snip | Update your graphics drivers |

---

## Project Structure

```
main.py                 Entry point — run this
install.bat             One-click setup for new machines
config.py               Settings (JSON-backed)
requirements.txt        Python dependencies
ui/                     PyQt5 interface
  overlay.py            Floating toolbar
  region_selector.py    Screen snipping tool
  ocr_overlay.py        OCR translation panel
pipeline/               Translation pipeline
  coordinator.py        Thread orchestration
ocr/                    Screen capture + EasyOCR
dictionary/             Korean dictionary (kengdic)
flashcard/              Web-based flashcard SPA
vocabulary/             Spaced repetition DB
models/                 ML models (local, ~2 GB)
```

---

*KIIP Snipping Tool — Created by Ashok*
