
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw" / "source_files"
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

report = []


def add(text=""):
    report.append(str(text))
    print(text)


# ------------------------------------------------
# LOAD RAW AND CLEANED DATA
# ------------------------------------------------

raw = pd.read_csv(
    RAW_DIR / "orders.csv",
    low_memory=False
)

all_tx = pd.read_csv(
    DATA_DIR / "cleaned_all_transactions.csv",
    low_memory=False
)

delivered = pd.read_csv(
    DATA_DIR / "cleaned_delivered_orders.csv",
    low_memory=False
)

refunds = pd.read_csv(
    DATA_DIR / "cleaned_refunds.csv",
    low_memory=False
)


# ------------------------------------------------
# 1. DUPLICATE ORDER ID INVESTIGATION
# ------------------------------------------------

add("\n" + "=" * 70)
add("1. DUPLICATE ORDER ID INVESTIGATION")
add("=" * 70)

duplicate_delivered = delivered[
    delivered.duplicated("order_id", keep=False)
].copy()

add(f"Delivered rows: {len(delivered):,}")
add(f"Unique delivered order IDs: {delivered.order_id.nunique():,}")
add(
    "Delivered rows belonging to repeated order IDs: "
    f"{len(duplicate_delivered):,}"
)
add(
    "Distinct repeated delivered order IDs: "
    f"{duplicate_delivered.order_id.nunique():,}"
)

# Check whether repeated delivered IDs have identical original fields.
original_columns = [
    "order_id", "customer_id", "store_id", "rider_id",
    "city", "created_at", "source_system", "status",
    "gmv", "discount", "delivery_fee", "promo_code",
    "promised_minutes", "delivered_minutes", "is_test"
]

available_columns = [
    col for col in original_columns if col in duplicate_delivered.columns
]

duplicate_groups = (
    duplicate_delivered
    .groupby("order_id")
    .agg(
        row_count=("order_id", "size"),
        customer_count=("customer_id", "nunique"),
        store_count=("store_id", "nunique"),
        created_at_count=("created_at_raw", "nunique"),
        gmv_count=("gmv", "nunique"),
        status_count=("status", "nunique")
    )
    .reset_index()
)

duplicate_groups["same_customer"] = (
    duplicate_groups["customer_count"] == 1
)

duplicate_groups["same_store"] = (
    duplicate_groups["store_count"] == 1
)

duplicate_groups["same_created_at"] = (
    duplicate_groups["created_at_count"] == 1
)

duplicate_groups["same_gmv"] = (
    duplicate_groups["gmv_count"] == 1
)

duplicate_groups.to_csv(
    REPORT_DIR / "duplicate_delivered_order_groups.csv",
    index=False
)

duplicate_delivered.to_csv(
    REPORT_DIR / "duplicate_delivered_order_rows.csv",
    index=False
)

add("\nRepeated delivered order ID group summary:")
add(duplicate_groups.head(15).to_string(index=False))


# ------------------------------------------------
# 2. REFUND LINK VALIDATION
# ------------------------------------------------

add("\n" + "=" * 70)
add("2. REFUND LINK VALIDATION")
add("=" * 70)

delivered_ids = set(delivered["order_id"].dropna())
refund_ids = set(refunds["order_id"].dropna())

matched_refund_ids = refund_ids.intersection(delivered_ids)
unmatched_refund_ids = refund_ids - delivered_ids

add(f"Refund transaction rows: {len(refunds):,}")
add(f"Unique refund order IDs: {len(refund_ids):,}")
add(f"Refund IDs matching delivered IDs: {len(matched_refund_ids):,}")
add(f"Refund IDs without delivered match: {len(unmatched_refund_ids):,}")

unmatched_refunds = refunds[
    refunds["order_id"].isin(unmatched_refund_ids)
].copy()

unmatched_refunds.to_csv(
    REPORT_DIR / "unmatched_refund_rows.csv",
    index=False
)

# Refund rows grouped by order ID.
refund_group = (
    refunds.groupby("order_id")
    .agg(
        refund_rows=("order_id", "size"),
        refund_gmv=("gmv", "sum")
    )
    .reset_index()
)

refund_group.to_csv(
    REPORT_DIR / "refunds_grouped_by_order.csv",
    index=False
)

add("\nRefund GMV summary:")
add(refunds["gmv"].describe().to_string())


# ------------------------------------------------
# 3. RAW UTC TIMESTAMP INVESTIGATION
# ------------------------------------------------

add("\n" + "=" * 70)
add("3. RAW UTC TIMESTAMP INVESTIGATION")
add("=" * 70)

raw["created_at"] = raw["created_at"].astype("string")
raw["source_system"] = raw["source_system"].astype("string")

# Explicit Z suffix indicates UTC.
z_mask = raw["created_at"].str.contains(
    r"Z\s*$",
    case=False,
    na=False,
    regex=True
)

# Explicit numeric timezone offset, e.g. +00:00.
offset_mask = raw["created_at"].str.contains(
    r"[+-]00:00\s*$",
    na=False,
    regex=True
)

utc_explicit_mask = z_mask | offset_mask

add(f"Raw timestamp rows: {len(raw):,}")
add(f"Rows explicitly marked with Z: {int(z_mask.sum()):,}")
add(f"Rows explicitly marked with +00:00: {int(offset_mask.sum()):,}")
add(
    "Rows explicitly marked as UTC (Z or +00:00): "
    f"{int(utc_explicit_mask.sum()):,}"
)

add("\nSource system counts:")
add(raw["source_system"].value_counts(dropna=False).to_string())

add("\nExplicit UTC markers by source system:")
add(
    raw.loc[utc_explicit_mask, "source_system"]
    .value_counts(dropna=False)
    .to_string()
)


# ------------------------------------------------
# 4. STATUS RECONCILIATION
# ------------------------------------------------

add("\n" + "=" * 70)
add("4. STATUS RECONCILIATION")
add("=" * 70)

add("Raw status counts:")
add(raw["status"].value_counts(dropna=False).to_string())

add("\nCleaned status counts:")
add(all_tx["status"].value_counts(dropna=False).to_string())

add("\nCleaned delivered night/day counts:")
add(
    delivered["hour_band"]
    .value_counts(dropna=False)
    .to_string()
)


# ------------------------------------------------
# 5. EXACT DUPLICATE RECONCILIATION
# ------------------------------------------------

add("\n" + "=" * 70)
add("5. EXACT DUPLICATE RECONCILIATION")
add("=" * 70)

raw_exact_duplicates = int(raw.duplicated().sum())

add(f"Exact duplicate rows in original raw file: {raw_exact_duplicates:,}")
add(
    "Rows after exact duplicate removal and before test filtering: "
    f"{len(raw) - raw_exact_duplicates:,}"
)
add(f"Cleaned transaction rows: {len(all_tx):,}")


# ------------------------------------------------
# SAVE REPORT
# ------------------------------------------------

report_path = REPORT_DIR / "validation_report.txt"

report_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

add("\n" + "=" * 70)
add("VALIDATION COMPLETED")
add(f"Report saved: {report_path}")
add("No dataset was modified by this validation script.")
