"""
KIIP Snipping Tool — Setup
Created by Ashok

Korean-to-English OCR screen translator for Windows.
"""

from setuptools import setup, find_packages

setup(
    name="kiip-snipping-tool",
    version="1.0.0",
    author="Ashok",
    description="KIIP Snipping Tool — Korean-to-English OCR screen translator",
    long_description=open("README.md", encoding="utf-8").read()
    if __import__("os").path.exists("README.md")
    else "",
    long_description_content_type="text/markdown",
    python_requires=">=3.10",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "flashcard": ["templates/*.html"],
    },
    entry_points={
        "console_scripts": [
            "kiip-snipping-tool=main:main",
        ],
    },
    install_requires=[
        "faster-whisper>=1.0.0",
        "ctranslate2>=4.0.0",
        "easyocr>=1.7.0",
        "torch>=2.0.0",
        "torchaudio>=2.0.0",
        "sentencepiece>=0.1.99",
        "transformers>=4.40.0",
        "konlpy>=0.6.0",
        "PyQt5>=5.15.0",
        "mss>=9.0.0",
        "PyAudioWPatch>=0.2.12.6",
        "keyboard>=0.13.5",
        "numpy>=1.24.0",
        "resampy>=0.4.3",
    ],
)
