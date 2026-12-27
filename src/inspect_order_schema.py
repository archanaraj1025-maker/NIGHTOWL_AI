
from pathlib import Path
import pandas as pd
import json

# =====================================================
# NIGHTOWL AI - SCHEMA INSPECTION
# No cleaning or modification of raw files.
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw" / "source_files"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

output = []


def write(text=""):
    output.append(str(text))


def inspect_file(filename):
    path = RAW_DIR / filename

    write("\n" + "=" * 75)
    write(f"FILE: {filename}")
    write("=" * 75)

    if not path.exists():
        write("FILE NOT FOUND")
        return None

    df = pd.read_csv(path, low_memory=False)

    write(f"Rows: {len(df):,}")
    write(f"Columns: {len(df.columns)}")
    write("\nCOLUMN DETAILS:")

    for col in df.columns:
        write(f"{col} | dtype={df[col].dtype} | missing={df[col].isna().sum():,}")

    write("\nFIRST 5 RECORDS:")
    write(df.head(5).to_string(index=False))

    return df


# -----------------------------------------------------
# 1. ORDERS
# -----------------------------------------------------

orders = inspect_file("orders.csv")

if orders is not None:

    cols = list(orders.columns)

    write("\nORDERS - POSSIBLE IMPORTANT COLUMNS")

    keywords = [
        "order", "customer", "store", "rider",
        "city", "status", "time", "date",
        "gmv", "amount", "price", "discount",
        "fee", "refund", "source", "promo",
        "promised", "delivered", "test"
    ]

    for col in cols:
        if any(word in col.lower() for word in keywords):
            write(f"Relevant column: {col}")

    # Repeated order identifiers
    order_id_cols = [
        c for c in cols if c.lower() == "order_id"
    ]

    write("\nORDER ID DUPLICATE ANALYSIS")

    for col in order_id_cols:
        write(f"Repeated {col} values: {orders[col].duplicated().sum():,}")
        write(f"Unique {col} values: {orders[col].nunique(dropna=True):,}")

        repeated = orders[
            orders[col].duplicated(keep=False)
        ]

        write("First 10 rows with repeated order IDs:")
        write(repeated.head(10).to_string(index=False))

    # Categorical values
    write("\nIMPORTANT CATEGORY VALUES")

    for col in cols:
        if any(word in col.lower() for word in [
            "status", "source_system", "city",
            "type", "promo", "test"
        ]):
            write(f"\n{col}:")
            write(
                orders[col]
                .value_counts(dropna=False)
                .head(30)
                .to_string()
            )

    # Date/time range and samples
    write("\nDATE/TIME COLUMN SAMPLES")

    for col in cols:
        if any(word in col.lower() for word in [
            "timestamp", "created_at", "delivered_at",
            "date", "time"
        ]):
            write(f"\n{col}:")
            write(
                orders[col]
                .dropna()
                .astype(str)
                .head(10)
                .to_string(index=False)
            )

    # Numeric value ranges
    write("\nNUMERIC COLUMN RANGES")

    numeric = orders.select_dtypes(include="number")

    if not numeric.empty:
        write(numeric.describe().to_string())


# -----------------------------------------------------
# 2. DIMENSION TABLES
# -----------------------------------------------------

for filename in [
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]:
    inspect_file(filename)


# -----------------------------------------------------
# 3. COST SHEET
# -----------------------------------------------------

write("\n" + "=" * 75)
write("FILE: cost_sheet.json")
write("=" * 75)

cost_path = RAW_DIR / "cost_sheet.json"

if cost_path.exists():
    with open(cost_path, "r", encoding="utf-8") as f:
        cost_data = json.load(f)

    write(json.dumps(cost_data, indent=4))


# -----------------------------------------------------
# 4. SAVE REPORT
# -----------------------------------------------------

report_path = REPORT_DIR / "cleaning_blueprint.txt"

report_path.write_text(
    "\n".join(output),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print("NIGHTOWL AI - SCHEMA INSPECTION COMPLETED")
print("=" * 65)
print(f"Report saved: {report_path}")
print("Raw dataset has not been modified.")
