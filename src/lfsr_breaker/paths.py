"""Shared file locations. Run the project commands from the repository root."""

from pathlib import Path

DATA_DIR = Path("data")
ORIGINAL_PDF = DATA_DIR / "original.pdf"
ENCRYPTED_FILE = DATA_DIR / "encrypted.bin"
DECRYPTED_PDF = DATA_DIR / "decrypted.pdf"

RESULTS_DIR = Path("results")
COMPLEXITY_CSV = RESULTS_DIR / "complexity_study.csv"
THRESHOLD_CSV = RESULTS_DIR / "threshold_study.csv"
PARALLEL_THRESHOLD_CSV = RESULTS_DIR / "parallel_threshold_study.csv"

FIGURES_DIR = Path("figures")
