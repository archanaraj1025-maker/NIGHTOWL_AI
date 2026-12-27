
from pathlib import Path
import pandas as pd
import numpy as np
import re

# ============================================================
# NIGHTOWL AI - DATA CLEANING PIPELINE
# Zippto Night Owl Dataset v1.1
# Raw files are NEVER modified.
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw" / "source_files"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

TIMEZONE = "Asia/Kolkata"

# Source-system convention from the dataset documentation:
# legacy_pos naive timestamps = UTC
# app naive timestamps = IST
SOURCE_TIMEZONES = {
    "legacy_pos": "UTC",
    "app": TIMEZONE
}

CITY_MAPPING = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

cleaning_log = []


def log(message):
    print(message)
    cleaning_log.append(str(message))


def normalize_city(value):
    if pd.isna(value):
        return np.nan

    key = str(value).strip().lower()
    key = re.sub(r"\s+", " ", key)

    return CITY_MAPPING.get(key, str(value).strip().title())


def convert_to_ist(row):
    """
    Convert one timestamp using its source system.

    Explicit timezone in timestamp:
        Respect its timezone and convert to IST.

    Naive legacy_pos timestamp:
        Interpret as UTC, then convert to IST.

    Naive app timestamp:
        Interpret as IST.

    Unknown source systems:
        Return NaT rather than guessing.
    """
    value = row["created_at"]
    source = str(row["source_system"]).strip().lower()

    if pd.isna(value):
        return pd.NaT

    try:
        timestamp = pd.Timestamp(value)

        if pd.isna(timestamp):
            return pd.NaT

        if timestamp.tzinfo is not None:
            return timestamp.tz_convert(TIMEZONE)

        assumed_timezone = SOURCE_TIMEZONES.get(source)

        if assumed_timezone is None:
            return pd.NaT

        return timestamp.tz_localize(
            assumed_timezone
        ).tz_convert(TIMEZONE)

    except (ValueError, TypeError, OverflowError):
        return pd.NaT


def save_csv(df, filename):
    path = PROCESSED_DIR / filename
    df.to_csv(path, index=False)
    log(f"Saved: {path} | Rows: {len(df):,}")


# ============================================================
# STEP 1: LOAD RAW ORDERS
# ============================================================

orders_path = RAW_DIR / "orders.csv"

if not orders_path.exists():
    raise FileNotFoundError(f"Missing file: {orders_path}")

orders = pd.read_csv(
    orders_path,
    low_memory=False
)

raw_rows = len(orders)

log("=" * 65)
log("NIGHTOWL AI - DATA CLEANING STARTED")
log("=" * 65)
log(f"Raw order rows: {raw_rows:,}")

required_columns = [
    "order_id",
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at",
    "source_system",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

missing_columns = [
    col for col in required_columns
    if col not in orders.columns
]

if missing_columns:
    raise ValueError(
        f"Required columns missing: {missing_columns}"
    )


# ============================================================
# STEP 2: REMOVE EXACT DUPLICATE ROWS ONLY
# ============================================================

exact_duplicate_count = int(
    orders.duplicated().sum()
)

orders = orders.drop_duplicates().copy()

log(f"Exact duplicate rows removed: {exact_duplicate_count:,}")
log(f"Rows after exact deduplication: {len(orders):,}")

# Do NOT drop duplicated order_id values here.
# Refunds can share an order_id with an original order.


# ============================================================
# STEP 3: STANDARDIZE TEXT AND STATUS FIELDS
# ============================================================

for col in [
    "order_id",
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "source_system",
    "status"
]:
    orders[col] = orders[col].astype("string").str.strip()

orders["status"] = orders["status"].str.upper()
orders["source_system"] = orders["source_system"].str.lower()

# Standardize city names.
orders["city_original"] = orders["city"]
orders["city"] = orders["city"].apply(normalize_city)

log(
    "Unique city names after standardization: "
    + str(sorted(orders["city"].dropna().unique().tolist()))
)


# ============================================================
# STEP 4: REMOVE CONFIRMED TEST ORDERS
# ============================================================

test_mask = (
    orders["is_test"]
    .astype("string")
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)

test_rows_removed = int(test_mask.sum())

orders = orders.loc[~test_mask].copy()

log(f"Confirmed test rows removed: {test_rows_removed:,}")
log(f"Rows after test removal: {len(orders):,}")


# ============================================================
# STEP 5: CONVERT TIMESTAMPS TO IST
# ============================================================

orders["created_at_raw"] = orders["created_at"]

orders["created_at_ist"] = pd.to_datetime(
    orders.apply(convert_to_ist, axis=1),
    errors="coerce",
    utc=True
).dt.tz_convert(TIMEZONE)

invalid_timestamps = int(
    orders["created_at_ist"].isna().sum()
)

log(f"Invalid/unconverted timestamps: {invalid_timestamps:,}")

# Save rows with invalid timestamps for investigation.
invalid_timestamp_rows = orders[
    orders["created_at_ist"].isna()
].copy()

save_csv(
    invalid_timestamp_rows,
    "invalid_timestamp_rows.csv"
)

# Keep only rows with valid timestamps in the analytical dataset.
orders = orders[
    orders["created_at_ist"].notna()
].copy()

# Extract business date and hour using IST.
orders["order_date_ist"] = (
    orders["created_at_ist"].dt.strftime("%Y-%m-%d")
)

orders["order_hour_ist"] = (
    orders["created_at_ist"].dt.hour
)

orders["order_week"] = (
    orders["created_at_ist"].dt.to_period("W").astype(str)
)

# Night is strictly 00:00 to before 04:00 IST.
orders["hour_band"] = np.where(
    orders["order_hour_ist"].between(0, 3),
    "Night",
    "Day"
)

log(
    "Night rows after IST conversion: "
    + str((orders["hour_band"] == "Night").sum())
)


# ============================================================
# STEP 6: CHECK DUPLICATED ORDER IDS WITHOUT DELETING THEM
# ============================================================

duplicate_id_mask = orders.duplicated(
    subset=["order_id"],
    keep=False
)

duplicate_id_rows = orders[
    duplicate_id_mask
].sort_values(["order_id", "status"])

duplicate_id_summary = (
    duplicate_id_rows
    .groupby("order_id")
    .agg(
        row_count=("order_id", "size"),
        distinct_statuses=("status", "nunique"),
        statuses=("status", lambda x: "|".join(sorted(x.unique())))
    )
    .reset_index()
)

save_csv(
    duplicate_id_rows,
    "repeated_order_id_rows_for_review.csv"
)

save_csv(
    duplicate_id_summary,
    "repeated_order_id_summary.csv"
)

log(
    "Rows with repeated order IDs preserved for review: "
    f"{len(duplicate_id_rows):,}"
)

log(
    "Distinct repeated order IDs: "
    f"{duplicate_id_summary['order_id'].nunique():,}"
)


# ============================================================
# STEP 7: IDENTIFY TRANSACTION TYPES
# ============================================================

delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

other_status = orders[
    ~orders["status"].isin(["DELIVERED", "REFUNDED"])
].copy()

log(f"Delivered rows: {len(delivered):,}")
log(f"Refund transaction rows: {len(refunds):,}")
log(f"Other status rows: {len(other_status):,}")

# Refunds are retained separately.
# Never add refund rows to the delivered-order count.


# ============================================================
# STEP 8: CHECK NEGATIVE GMV AND REFUND DATA
# ============================================================

negative_gmv_rows = orders[
    orders["gmv"] < 0
].copy()

save_csv(
    negative_gmv_rows,
    "negative_gmv_rows_for_review.csv"
)

log(
    f"Negative GMV transaction rows: {len(negative_gmv_rows):,}"
)

# Keep all refund rows even if some refund values need investigation.
# Do not delete them automatically.


# ============================================================
# STEP 9: CREATE ANALYTICAL COLUMNS
# ============================================================

for df in [delivered, refunds, other_status]:

    df["gmv"] = pd.to_numeric(
        df["gmv"], errors="coerce"
    )

    df["discount"] = pd.to_numeric(
        df["discount"], errors="coerce"
    )

    df["delivery_fee"] = pd.to_numeric(
        df["delivery_fee"], errors="coerce"
    )

    df["promised_minutes"] = pd.to_numeric(
        df["promised_minutes"], errors="coerce"
    )

    df["delivered_minutes"] = pd.to_numeric(
        df["delivered_minutes"], errors="coerce"
    )

# Delivery timeliness: actual delivery duration compared
# with promised duration.
delivered["is_on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

# Calculate net revenue before rider, packaging and store costs.
# This follows the challenge cost-sheet definition.
delivered["net_revenue_before_operating_cost"] = (
    0.22 * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

# Refund GMV is retained as a separate negative transaction.
# Final refund-rate calculation will link it to original orders.


# ============================================================
# STEP 10: SAVE CLEANED TRANSACTION DATASETS
# ============================================================

save_csv(
    orders,
    "cleaned_all_transactions.csv"
)

save_csv(
    delivered,
    "cleaned_delivered_orders.csv"
)

save_csv(
    refunds,
    "cleaned_refunds.csv"
)

save_csv(
    other_status,
    "cleaned_other_status_orders.csv"
)


# ============================================================
# STEP 11: CLEAN DIMENSION TABLES
# ============================================================

dimension_files = [
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv"
]

for filename in dimension_files:

    path = RAW_DIR / filename

    if not path.exists():
        log(f"Dimension file missing: {filename}")
        continue

    dimension = pd.read_csv(path, low_memory=False)

    original_count = len(dimension)

    exact_duplicates = int(
        dimension.duplicated().sum()
    )

    dimension = dimension.drop_duplicates().copy()

    if "city" in dimension.columns:
        dimension["city"] = dimension["city"].apply(
            normalize_city
        )

    output_name = "cleaned_" + filename

    save_csv(dimension, output_name)

    log(
        f"{filename}: {original_count:,} original rows, "
        f"{exact_duplicates:,} exact duplicates removed, "
        f"{len(dimension):,} remaining rows"
    )


# ============================================================
# STEP 12: DATA QUALITY RECONCILIATION
# ============================================================

reconciliation = pd.DataFrame([
    {
        "metric": "Raw order rows",
        "count": raw_rows
    },
    {
        "metric": "Exact duplicate rows removed",
        "count": exact_duplicate_count
    },
    {
        "metric": "Test rows removed",
        "count": test_rows_removed
    },
    {
        "metric": "Invalid timestamp rows excluded",
        "count": invalid_timestamps
    },
    {
        "metric": "Cleaned transaction rows",
        "count": len(orders)
    },
    {
        "metric": "Delivered rows",
        "count": len(delivered)
    },
    {
        "metric": "Refund rows preserved",
        "count": len(refunds)
    },
    {
        "metric": "Other status rows",
        "count": len(other_status)
    },
    {
        "metric": "Repeated order ID rows preserved for review",
        "count": len(duplicate_id_rows)
    }
])

reconciliation_path = (
    REPORT_DIR / "cleaning_reconciliation.csv"
)

reconciliation.to_csv(
    reconciliation_path,
    index=False
)

save_csv(
    reconciliation,
    "cleaning_reconciliation_processed.csv"
)


# ============================================================
# STEP 13: WRITE CLEANING REPORT
# ============================================================

report_path = REPORT_DIR / "data_cleaning_report.txt"

with open(report_path, "w", encoding="utf-8") as file:

    file.write("NIGHTOWL AI - DATA CLEANING REPORT\n")
    file.write("=" * 65 + "\n\n")

    file.write("\n".join(cleaning_log))

    file.write("\n\n" + "=" * 65)
    file.write("\nFINAL RECONCILIATION\n")
    file.write("=" * 65 + "\n")

    file.write(
        reconciliation.to_string(index=False)
    )

    file.write(
        "\n\nIMPORTANT NOTES:\n"
        "- Only exact duplicate rows were automatically removed.\n"
        "- Repeated order IDs were preserved for review.\n"
        "- Test rows were excluded using is_test.\n"
        "- Refund rows were retained separately.\n"
        "- Timestamps were converted to IST using source-system rules.\n"
        "- Invalid timestamps were excluded from the analytical dataset "
        "and saved separately.\n"
        "- Original raw data was not modified.\n"
    )


# ============================================================
# FINAL OUTPUT
# ============================================================

print("\n" + "=" * 65)
print("NIGHTOWL AI - DATA CLEANING COMPLETED")
print("=" * 65)

print(f"Raw rows: {raw_rows:,}")
print(f"Exact duplicates removed: {exact_duplicate_count:,}")
print(f"Test rows removed: {test_rows_removed:,}")
print(f"Invalid timestamps excluded: {invalid_timestamps:,}")
print(f"Cleaned transactions: {len(orders):,}")
print(f"Delivered orders: {len(delivered):,}")
print(f"Refund rows preserved: {len(refunds):,}")

print("\nReports:")
print("reports/data_cleaning_report.txt")
print("reports/cleaning_reconciliation.csv")

print("\nProcessed data:")
print("data/processed/cleaned_delivered_orders.csv")
print("data/processed/cleaned_refunds.csv")

print("\nOriginal raw dataset remains unchanged.")
