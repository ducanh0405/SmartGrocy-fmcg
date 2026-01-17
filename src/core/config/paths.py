"""
Path Configuration

Centralized path management to avoid hardcoded paths.
Uses pathlib for cross-platform compatibility.
"""

import os
from pathlib import Path

# Project Root (calculated relative to this file: src/core/config/paths.py -> ../../../)
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent

# Data Directories
DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_ROOT / "data"))

RAW_DATA_PATH = DATA_DIR / "1_raw"
PROCESSED_DATA_PATH = DATA_DIR / "2_processed"
FEATURE_DATA_PATH = DATA_DIR / "3_features"
ANALYTICS_DATA_PATH = DATA_DIR / "4_analytics"
BUSINESS_DATA_PATH = DATA_DIR / "5_business"

# Models
MODELS_DIR = PROJECT_ROOT / "models"

# Reports
REPORTS_DIR = PROJECT_ROOT / "reports"

# Logs
LOGS_DIR = PROJECT_ROOT / "logs"

def ensure_directories():
    """Ensure all core directories exist."""
    for path in [
        DATA_DIR, RAW_DATA_PATH, PROCESSED_DATA_PATH, 
        FEATURE_DATA_PATH, ANALYTICS_DATA_PATH, BUSINESS_DATA_PATH,
        MODELS_DIR, REPORTS_DIR, LOGS_DIR
    ]:
        path.mkdir(parents=True, exist_ok=True)
