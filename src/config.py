from pathlib import Path

# Main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Other project directories
NOTEBOOK_DIR = BASE_DIR / "notebooks"
SQL_DIR = BASE_DIR / "sql"
REPORT_DIR = BASE_DIR / "reports"

# Project details
PROJECT_NAME = "NIGHTOWL AI"

PROJECT_TAGLINE = (
    "Beyond Orders. Into Midnight Profit."
)

# Challenge definitions
NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 4

LAUNCH_DATE = "2026-09-28"

TIMEZONE = "Asia/Kolkata"

# Business cost assumptions from challenge
GROSS_MARGIN_RATE = 0.22
PACKAGING_COST = 7
NIGHT_STORE_COST = 2300