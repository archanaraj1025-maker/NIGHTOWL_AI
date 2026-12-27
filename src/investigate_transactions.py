
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw" / "source_files"
OUT = BASE / "reports"

OUT.mkdir(exist_ok=True)

orders = pd.read_csv(
    RAW / "orders.csv",
    low_memory=False
)

orders["order_id"] = (
    orders["order_id"].astype("string").str.strip()
)

orders["status"] = (
    orders["status"].astype("string").str.strip().str.upper()
)

# ------------------------------------------------
# 1. ID MATCHING ACROSS ALL STATUSES
# ------------------------------------------------

delivered = orders[orders["status"] == "DELIVERED"]
refunds = orders[orders["status"] == "REFUNDED"]
cancelled = orders[orders["status"] == "CANCELLED"]

delivered_ids = set(delivered.order_id.dropna())
refund_ids = set(refunds.order_id.dropna())
cancelled_ids = set(cancelled.order_id.dropna())
all_ids = set(orders.order_id.dropna())

print("\n========== ID MATCHING ==========")
print("Delivered IDs:", len(delivered_ids))
print("Refund IDs:", len(refund_ids))
print("Cancelled IDs:", len(cancelled_ids))

print(
    "Refund IDs matching delivered:",
    len(refund_ids & delivered_ids)
)

print(
    "Refund IDs matching cancelled:",
    len(refund_ids & cancelled_ids)
)

print(
    "Refund IDs matching any non-refund row:",
    len(refund_ids & (all_ids - refund_ids))
)

# Export sample refunds
refunds.head(30).to_csv(
    OUT / "refund_sample.csv",
    index=False
)

# ------------------------------------------------
# 2. CHECK ORDER ID FORMATS
# ------------------------------------------------

print("\n========== ID SAMPLES ==========")

print("\nDelivered IDs:")
print(delivered.order_id.head(15).to_list())

print("\nRefund IDs:")
print(refunds.order_id.head(15).to_list())

# ------------------------------------------------
# 3. DUPLICATE DELIVERED ORDER DETAILS
# ------------------------------------------------

duplicate_ids = delivered.loc[
    delivered.duplicated("order_id", keep=False),
    "order_id"
].dropna().unique()

duplicate_details = delivered[
    delivered["order_id"].isin(duplicate_ids)
].sort_values(["order_id", "created_at"])

duplicate_details.to_csv(
    OUT / "duplicate_delivered_full_details.csv",
    index=False
)

print("\n========== DUPLICATE DETAILS ==========")
print("Repeated order IDs:", len(duplicate_ids))
print(
    duplicate_details[
        [
            "order_id", "customer_id", "store_id",
            "city", "created_at", "source_system",
            "gmv", "discount", "delivery_fee",
            "delivered_minutes"
        ]
    ].head(20).to_string(index=False)
)

# ------------------------------------------------
# 4. STATUS COMBINATIONS FOR REPEATED IDS
# ------------------------------------------------

status_combinations = (
    orders.groupby("order_id")
    .agg(
        row_count=("order_id", "size"),
        statuses=(
            "status",
            lambda x: " | ".join(sorted(set(x.dropna())))
        ),
        customer_count=("customer_id", "nunique"),
        gmv_count=("gmv", "nunique")
    )
    .reset_index()
)

status_combinations = status_combinations[
    status_combinations["row_count"] > 1
]

status_combinations.to_csv(
    OUT / "all_repeated_order_statuses.csv",
    index=False
)

print("\nRepeated IDs across all statuses:")
print(len(status_combinations))

print(
    status_combinations["statuses"]
    .value_counts()
    .head(20)
    .to_string()
)

print("\nDiagnostic files saved in reports/")
