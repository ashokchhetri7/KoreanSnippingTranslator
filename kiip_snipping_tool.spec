# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for KIIP Snipping Tool
Created by Ashok

Build:  pyinstaller kiip_snipping_tool.spec
Output: dist/KIIP Snipping Tool/
"""

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect hidden imports that PyInstaller misses
hidden_imports = [
    "konlpy",
    "konlpy.tag",
    "konlpy.tag._okt",
    "easyocr",
    "mss",
    "mss.windows",
    "keyboard",
    "keyboard._winkeyboard",
    "sentencepiece",
    "ctranslate2",
    "faster_whisper",
    "resampy",
    "torch",
    "torchaudio",
    "numpy",
    "PIL",
]

# Data files to bundle
datas = [
    # Flashcard web UI
    ("flashcard/templates", "flashcard/templates"),
    # Models (user must place these before building)
    ("models/dictionary", "models/dictionary"),
    ("models/translation", "models/translation"),
    ("models/vad", "models/vad"),
]

# Add whisper model if present
if os.path.exists("models/whisper"):
    datas.append(("models/whisper", "models/whisper"))

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy.tests"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KIIP Snipping Tool",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # No console window — GUI only
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version="version_info.txt",
    icon="assets/icon.ico" if os.path.exists("assets/icon.ico") else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="KIIP Snipping Tool",
)
