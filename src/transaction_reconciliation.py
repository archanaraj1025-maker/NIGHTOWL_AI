
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw" / "source_files"
OUT = BASE / "reports"

OUT.mkdir(exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv", low_memory=False)

# Standardize text fields
for col in ["order_id", "customer_id", "store_id",
            "source_system", "status", "city"]:
    orders[col] = orders[col].astype("string").str.strip()

orders["status"] = orders["status"].str.upper()

# --------------------------------------------------
# 1. REFUND ID LINKAGE
# --------------------------------------------------

refunds = orders[orders["status"] == "REFUNDED"].copy()
delivered = orders[orders["status"] == "DELIVERED"].copy()

# Remove only the final -R suffix from refund IDs
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

delivered_ids = set(delivered["order_id"].dropna())

refunds["refund_matches_delivered"] = (
    refunds["original_order_id"].isin(delivered_ids)
)

refunds["refund_matches_any_transaction"] = (
    refunds["original_order_id"].isin(
        set(orders["order_id"].dropna())
    )
)

print("\n========== REFUND LINKAGE ==========")
print("Refund rows:", len(refunds))
print("Unique refund transaction IDs:", refunds.order_id.nunique())
print(
    "Refund rows linked to delivered IDs:",
    refunds.refund_matches_delivered.sum()
)
print(
    "Unique original IDs linked to delivered:",
    refunds.loc[
        refunds.refund_matches_delivered,
        "original_order_id"
    ].nunique()
)
print(
    "Refund rows with no delivered match:",
    (~refunds.refund_matches_delivered).sum()
)

print("\nRefund suffix examples:")
print(
    refunds[
        ["order_id", "original_order_id", "gmv",
         "customer_id", "store_id"]
    ].head(15).to_string(index=False)
)

refunds.to_csv(OUT / "refund_linkage_details.csv", index=False)

# --------------------------------------------------
# 2. NORMALIZE TIMESTAMPS TO IST
# --------------------------------------------------

def convert_to_ist(row):
    value = row["created_at"]
    source = row["source_system"]

    if pd.isna(value):
        return pd.NaT

    if source == "legacy_pos":
        # Legacy POS timestamps are explicitly UTC
        return (
            pd.to_datetime(value, utc=True, errors="coerce")
            .tz_convert("Asia/Kolkata")
        )

    # App timestamps are local IST timestamps without timezone
    timestamp = pd.to_datetime(value, errors="coerce")

    if pd.isna(timestamp):
        return pd.NaT

    if timestamp.tzinfo is None:
        return timestamp.tz_localize("Asia/Kolkata")

    return timestamp.tz_convert("Asia/Kolkata")


delivered["created_at_ist_check"] = delivered.apply(
    convert_to_ist, axis=1
)

# --------------------------------------------------
# 3. CLASSIFY REPEATED DELIVERED ORDER IDS
# --------------------------------------------------

duplicate_ids = delivered.loc[
    delivered.duplicated("order_id", keep=False),
    "order_id"
].dropna().unique()

duplicate_rows = delivered[
    delivered["order_id"].isin(duplicate_ids)
].copy()

summary = (
    duplicate_rows.groupby("order_id")
    .agg(
        row_count=("order_id", "size"),
        source_count=("source_system", "nunique"),
        sources=(
            "source_system",
            lambda x: " | ".join(sorted(set(x.dropna())))
        ),
        customer_count=("customer_id", "nunique"),
        store_count=("store_id", "nunique"),
        timestamp_count=("created_at_ist_check", "nunique"),
        gmv_count=("gmv", "nunique"),
        discount_count=("discount", "nunique"),
        fee_count=("delivery_fee", "nunique"),
        delivered_minutes_count=("delivered_minutes", "nunique")
    )
    .reset_index()
)

def classify(row):
    if row["customer_count"] > 1 or row["store_count"] > 1:
        return "CONFLICT_DIFFERENT_CUSTOMER_OR_STORE"

    if row["timestamp_count"] > 1:
        return "CONFLICT_DIFFERENT_NORMALIZED_TIMESTAMP"

    if (
        row["gmv_count"] == 1
        and row["discount_count"] == 1
        and row["fee_count"] == 1
        and row["delivered_minutes_count"] == 1
    ):
        if row["source_count"] > 1:
            return "CROSS_SOURCE_SAME_ORDER"
        return "SAME_SOURCE_REPEATED_ORDER"

    return "FINANCIAL_OR_DELIVERY_FIELD_CONFLICT"


summary["classification"] = summary.apply(classify, axis=1)

summary.to_csv(
    OUT / "delivered_duplicate_classification.csv",
    index=False
)

duplicate_rows.to_csv(
    OUT / "delivered_duplicate_timestamp_details.csv",
    index=False
)

print("\n========== DELIVERED DUPLICATE CLASSIFICATION ==========")
print("Repeated delivered order IDs:", len(summary))
print("\nClassification counts:")
print(summary["classification"].value_counts().to_string())

print("\nSample classification:")
print(summary.head(20).to_string(index=False))

print("\nReports saved in:", OUT)
