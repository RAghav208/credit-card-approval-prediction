"""Paths, column groups and shared settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = ROOT / "data" / "raw" / "crx.data"
PROCESSED_FILE = ROOT / "data" / "processed" / "credit_approval_clean.csv"
FIGURE_DIR = ROOT / "outputs" / "figures"
PRINT_FIGURE_DIR = ROOT / "outputs" / "figures_print"
RESULTS_FILE = ROOT / "outputs" / "results.json"

RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_FOLDS = 5
CV_REPEATS = 10

# UCI anonymised the column names (A1..A16). These are the community-inferred
# names, documented in the report as inferred rather than official.
COLUMNS = [
    "Gender", "Age", "Debt", "Married", "BankCustomer", "EducationLevel",
    "Ethnicity", "YearsEmployed", "PriorDefault", "Employed", "CreditScore",
    "DriversLicense", "Citizen", "ZipCode", "Income", "Approved",
]

# ZipCode is dropped: 170 levels in 690 rows, and it proxies for geography.
DROPPED = ["ZipCode"]

NUMERIC = ["Age", "Debt", "YearsEmployed", "CreditScore", "Income"]
CATEGORICAL = [
    "Gender", "Married", "BankCustomer", "EducationLevel", "Ethnicity",
    "PriorDefault", "Employed", "DriversLicense", "Citizen",
]
FEATURES = NUMERIC + CATEGORICAL
PROTECTED = ["Gender", "Ethnicity"]

TARGET = "Approved"
POSITIVE = "+"

# A9 codes. The community name "PriorDefault" is misleading: t is associated
# with 78.7% approval, so t marks a clean record and f an adverse one.
PRIOR_DEFAULT_LABELS = {"t": "t  (clean record)", "f": "f  (adverse record)"}

APPROVED_COLOUR = "#2a78d6"
DENIED_COLOUR = "#eb6834"
INK = "#0b0b0b"
SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE_GREY = "#c3c2b7"
SURFACE = "#fcfcfb"
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
