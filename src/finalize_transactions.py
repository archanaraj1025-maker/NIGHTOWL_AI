
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw" / "source_files"
OUT = BASE / "data" / "processed"
REPORTS = BASE / "reports"

OUT.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("NIGHTOWL AI - FINAL TRANSACTION RECONCILIATION")
print("=" * 65)

# --------------------------------------------------
# 1. LOAD RAW DATA
# --------------------------------------------------

orders = pd.read_csv(RAW / "orders.csv", low_memory=False)
stores = pd.read_csv(RAW / "stores.csv")

raw_count = len(orders)

# Standardize text
for col in [
    "order_id", "customer_id", "store_id", "rider_id",
    "city", "source_system", "status"
]:
    orders[col] = orders[col].astype("string").str.strip()

orders["status"] = orders["status"].str.upper()

# --------------------------------------------------
# 2. REMOVE EXACT DUPLICATE ROWS
# --------------------------------------------------

before = len(orders)
orders = orders.drop_duplicates().copy()
exact_duplicates = before - len(orders)

# --------------------------------------------------
# 3. REMOVE TEST ORDERS
# --------------------------------------------------

orders["is_test"] = (
    orders["is_test"].astype(str).str.strip().str.lower()
    .isin(["true", "1", "yes"])
)

test_rows = int(orders["is_test"].sum())
orders = orders[~orders["is_test"]].copy()

# --------------------------------------------------
# 4. STANDARDIZE CITY NAMES
# --------------------------------------------------

city_map = {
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

orders["city"] = (
    orders["city"].str.lower().map(city_map)
)

# --------------------------------------------------
# 5. CONVERT TIMESTAMPS TO IST
# --------------------------------------------------

def to_ist(row):
    value = row["created_at"]

    if pd.isna(value):
        return pd.NaT

    parsed = pd.to_datetime(value, errors="coerce")

    if pd.isna(parsed):
        return pd.NaT

    if row["source_system"] == "legacy_pos":
        # Explicit UTC source
        if parsed.tzinfo is None:
            parsed = parsed.tz_localize("UTC")
        else:
            parsed = parsed.tz_convert("UTC")

        return parsed.tz_convert("Asia/Kolkata")

    # App timestamps without timezone are IST
    if parsed.tzinfo is None:
        return parsed.tz_localize("Asia/Kolkata")

    return parsed.tz_convert("Asia/Kolkata")


orders["created_at_ist"] = orders.apply(to_ist, axis=1)

invalid_timestamps = int(orders["created_at_ist"].isna().sum())

orders = orders.dropna(
    subset=["created_at_ist", "order_id"]
).copy()

# --------------------------------------------------
# 6. SEPARATE TRANSACTION TYPES
# --------------------------------------------------

delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

other = orders[
    ~orders["status"].isin(["DELIVERED", "REFUNDED"])
].copy()

# --------------------------------------------------
# 7. LINK REFUNDS USING -R SUFFIX
# --------------------------------------------------

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

delivered_ids = set(delivered["order_id"])

refunds["matched"] = refunds[
    "original_order_id"
].isin(delivered_ids)

unmatched_refunds = refunds[~refunds["matched"]].copy()

matched_refunds = refunds[refunds["matched"]].copy()

# Aggregate multiple refunds belonging to one order
refund_summary = (
    matched_refunds.groupby("original_order_id")
    .agg(
        refund_gmv=("gmv", "sum"),
        refund_transaction_count=("order_id", "nunique")
    )
    .reset_index()
)

# --------------------------------------------------
# 8. VERIFY REPEATED DELIVERED ORDER IDs
# --------------------------------------------------

check_columns = [
    "customer_id", "store_id", "rider_id",
    "created_at_ist", "gmv", "discount",
    "delivery_fee", "promised_minutes",
    "delivered_minutes"
]

duplicate_groups = (
    delivered.groupby("order_id")[check_columns]
    .nunique(dropna=False)
)

conflicting_ids = duplicate_groups[
    (duplicate_groups > 1).any(axis=1)
].index

conflicts = delivered[
    delivered["order_id"].isin(conflicting_ids)
].copy()

conflicts.to_csv(
    REPORTS / "unresolved_duplicate_conflicts.csv",
    index=False
)

# Stop if duplicate IDs contain conflicting order details
if len(conflicting_ids) > 0:
    print("ERROR: Conflicting duplicate order IDs found.")
    print("Conflict groups:", len(conflicting_ids))
    print("See reports/unresolved_duplicate_conflicts.csv")
    raise SystemExit(
        "Resolve conflicts before creating final order data."
    )

# Count repeated order IDs before deduplication
repeated_ids = delivered[
    delivered.duplicated("order_id", keep=False)
]["order_id"].nunique()

delivered_before_dedup = len(delivered)

# One business order = one unique order_id
delivered = (
    delivered.sort_values(
        ["order_id", "source_system"]
    )
    .drop_duplicates("order_id", keep="first")
    .copy()
)

duplicate_business_rows_removed = (
    delivered_before_dedup - len(delivered)
)

# --------------------------------------------------
# 9. ADD REFUND INFORMATION TO DELIVERED ORDERS
# --------------------------------------------------

delivered = delivered.merge(
    refund_summary,
    left_on="order_id",
    right_on="original_order_id",
    how="left"
)

delivered["refund_gmv"] = (
    delivered["refund_gmv"].fillna(0)
)

delivered["refund_transaction_count"] = (
    delivered["refund_transaction_count"].fillna(0).astype(int)
)

delivered["net_gmv"] = (
    delivered["gmv"] + delivered["refund_gmv"]
)

# --------------------------------------------------
# 10. CREATE TIME FEATURES
# --------------------------------------------------

delivered["order_date_ist"] = (
    delivered["created_at_ist"].dt.date
)

delivered["order_hour_ist"] = (
    delivered["created_at_ist"].dt.hour
)

delivered["hour_band"] = delivered[
    "order_hour_ist"
].apply(lambda h: "Night" if 0 <= h < 4 else "Day")

delivered["week_start"] = (
    delivered["created_at_ist"]
    .dt.tz_localize(None)
    .dt.to_period("W")
    .dt.start_time
)

launch = pd.Timestamp("2026-09-28").tz_localize(
    "Asia/Kolkata"
)

delivered["since_launch"] = (
    delivered["created_at_ist"] >= launch
)

# --------------------------------------------------
# 11. SAVE FINAL DATASETS
# --------------------------------------------------

delivered.to_csv(
    OUT / "final_delivered_orders.csv",
    index=False
)

matched_refunds.to_csv(
    OUT / "final_linked_refunds.csv",
    index=False
)

unmatched_refunds.to_csv(
    REPORTS / "final_unmatched_refunds.csv",
    index=False
)

other.to_csv(
    OUT / "final_other_transactions.csv",
    index=False
)

# --------------------------------------------------
# 12. RECONCILIATION REPORT
# --------------------------------------------------

results = {
    "Raw rows": raw_count,
    "Exact duplicate rows removed": exact_duplicates,
    "Test rows removed": test_rows,
    "Invalid timestamps excluded": invalid_timestamps,
    "Delivered rows before business dedup": delivered_before_dedup,
    "Repeated delivered order ID groups": repeated_ids,
    "Repeated business rows removed": duplicate_business_rows_removed,
    "Final unique delivered orders": len(delivered),
    "Refund transaction rows": len(refunds),
    "Matched refund rows": len(matched_refunds),
    "Unmatched refund rows": len(unmatched_refunds),
    "Unique refunded orders": refund_summary["original_order_id"].nunique(),
    "Night delivered orders": int((delivered["hour_band"] == "Night").sum()),
    "Day delivered orders": int((delivered["hour_band"] == "Day").sum()),
    "Delivered orders since launch": int(delivered["since_launch"].sum())
}

report = pd.DataFrame(
    list(results.items()),
    columns=["Metric", "Value"]
)

report.to_csv(
    REPORTS / "final_transaction_reconciliation.csv",
    index=False
)

print("\n========== FINAL RECONCILIATION ==========")
for key, value in results.items():
    print(f"{key}: {value}")

print("\nSaved:")
print("data/processed/final_delivered_orders.csv")
print("data/processed/final_linked_refunds.csv")
print("reports/final_transaction_reconciliation.csv")

print("\nFINAL TRANSACTION RECONCILIATION COMPLETED")
