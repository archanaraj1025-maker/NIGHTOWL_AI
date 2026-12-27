
from pathlib import Path
import json
import pandas as pd
import numpy as np

# --------------------------------------------------
# 1. PATHS AND SETTINGS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

ORDERS_FILE = ROOT / "data/processed/final_delivered_orders.csv"
STORES_FILE = ROOT / "data/raw/source_files/stores.csv"
RIDER_COST_FILE = ROOT / "data/raw/source_files/cost_rider_by_hour.csv"
COST_FILE = ROOT / "data/raw/source_files/cost_sheet.json"

OUTPUT_DIR = ROOT / "data/processed"
REPORT_DIR = ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

print("\nLoading project data...")

orders = pd.read_csv(ORDERS_FILE)
stores = pd.read_csv(STORES_FILE)
rider_costs = pd.read_csv(RIDER_COST_FILE)

with open(COST_FILE, "r", encoding="utf-8") as f:
    cost_config = json.load(f)

GM_RATE = float(cost_config["gross_margin_on_goods"])
PACKAGING_COST = float(cost_config["packaging_cost_per_order"])
NIGHT_STORE_COST = float(
    cost_config["night_store_cost_per_store_per_night_inr"]
)

# --------------------------------------------------
# 3. VALIDATE AND PREPARE DATA
# --------------------------------------------------

required_order_columns = [
    "order_id", "store_id", "city", "gmv", "discount",
    "delivery_fee", "refund_gmv", "order_date_ist",
    "order_hour_ist", "hour_band", "since_launch"
]

missing = [
    col for col in required_order_columns
    if col not in orders.columns
]

if missing:
    raise ValueError(f"Missing order columns: {missing}")

orders["order_date_ist"] = pd.to_datetime(
    orders["order_date_ist"], errors="coerce"
).dt.date

orders["order_hour_ist"] = pd.to_numeric(
    orders["order_hour_ist"], errors="coerce"
)

for col in ["gmv", "discount", "delivery_fee", "refund_gmv"]:
    orders[col] = pd.to_numeric(orders[col], errors="coerce").fillna(0)

orders["since_launch"] = (
    orders["since_launch"].astype(str).str.lower().isin(["true", "1"])
)

# This analysis uses only delivered orders since launch.
orders = orders[orders["since_launch"]].copy()

if orders.empty:
    raise ValueError("No delivered orders found since launch.")

if orders["order_id"].duplicated().any():
    raise ValueError("Duplicate order IDs found in final delivered dataset.")

if orders["order_date_ist"].isna().any():
    raise ValueError("Some order dates could not be parsed.")

if orders["order_hour_ist"].isna().any():
    raise ValueError("Some order hours could not be parsed.")

orders["order_hour_ist"] = orders["order_hour_ist"].astype(int)

# Confirm Night / Day classification from hour.
orders["hour_band"] = np.where(
    orders["order_hour_ist"].between(0, 3),
    "Night",
    "Day"
)

# --------------------------------------------------
# 4. RIDER COST
# --------------------------------------------------

rider_costs["hour"] = pd.to_numeric(
    rider_costs["hour"], errors="raise"
).astype(int)

rider_costs["rider_cost_per_order"] = pd.to_numeric(
    rider_costs["rider_cost_per_order"], errors="raise"
)

if rider_costs["hour"].duplicated().any():
    raise ValueError("Duplicate hours found in rider cost sheet.")

rider_map = rider_costs.set_index("hour")[
    "rider_cost_per_order"
].to_dict()

orders["rider_cost"] = orders["order_hour_ist"].map(rider_map)

if orders["rider_cost"].isna().any():
    missing_hours = sorted(
        orders.loc[orders["rider_cost"].isna(), "order_hour_ist"].unique()
    )
    raise ValueError(f"Rider costs missing for hours: {missing_hours}")

# --------------------------------------------------
# 5. NET REVENUE
# --------------------------------------------------

# Refund GMV is negative and is added to original GMV.
# Delivery fee is retained as recorded in the original order.
orders["net_goods_value"] = (
    orders["gmv"] + orders["refund_gmv"] - orders["discount"]
)

orders["net_revenue"] = (
    GM_RATE * orders["net_goods_value"]
    + orders["delivery_fee"]
)

# --------------------------------------------------
# 6. PREPARE NIGHT-ENABLED STORE-NIGHTS
# --------------------------------------------------

stores["night_enabled"] = (
    stores["night_enabled"].astype(str).str.lower()
    .isin(["true", "1", "yes"])
)

stores["city"] = stores["city"].astype(str).str.strip()

night_stores = stores[stores["night_enabled"]].copy()

if night_stores.empty:
    raise ValueError("No night-enabled stores found.")

unknown_stores = set(orders["store_id"]) - set(stores["store_id"])

if unknown_stores:
    raise ValueError(
        f"Orders contain store IDs missing from stores.csv: "
        f"{list(unknown_stores)[:10]}"
    )

# Latest date in the delivered-order dataset defines the
# end of the observed analysis period.
last_observed_date = max(orders["order_date_ist"])

night_dates = pd.date_range(
    start=LAUNCH_DATE,
    end=pd.Timestamp(last_observed_date),
    freq="D"
).date

# Every night-enabled store incurs fixed cost on every
# night from launch through the observed end date.
store_nights = night_stores[
    ["store_id", "city"]
].assign(_key=1).merge(
    pd.DataFrame({"night_date": night_dates, "_key": 1}),
    on="_key"
).drop(columns="_key")

store_nights["fixed_store_cost"] = NIGHT_STORE_COST

# Count delivered night orders per store per date.
night_orders = orders[orders["hour_band"] == "Night"].copy()

store_night_counts = (
    night_orders.groupby(
        ["store_id", "order_date_ist"]
    )
    .size()
    .reset_index(name="night_order_count")
    .rename(columns={"order_date_ist": "night_date"})
)

store_nights = store_nights.merge(
    store_night_counts,
    on=["store_id", "night_date"],
    how="left"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"].fillna(0).astype(int)
)

store_nights["is_zero_order_night"] = (
    store_nights["night_order_count"] == 0
)

store_nights["allocated_cost_per_order"] = np.where(
    store_nights["night_order_count"] > 0,
    NIGHT_STORE_COST / store_nights["night_order_count"],
    0
)

# --------------------------------------------------
# 7. ALLOCATE STORE COST TO NIGHT ORDERS
# --------------------------------------------------

orders = orders.merge(
    store_nights[
        [
            "store_id", "night_date",
            "night_order_count", "allocated_cost_per_order"
        ]
    ].rename(columns={"night_date": "order_date_ist"}),
    on=["store_id", "order_date_ist"],
    how="left"
)

orders["night_store_cost_per_order"] = np.where(
    orders["hour_band"] == "Night",
    orders["allocated_cost_per_order"].fillna(0),
    0
)

orders.drop(
    columns=["night_order_count", "allocated_cost_per_order"],
    inplace=True
)

# --------------------------------------------------
# 8. ORDER-LEVEL CONTRIBUTION
# --------------------------------------------------

orders["packaging_cost"] = PACKAGING_COST

orders["contribution_before_store_cost"] = (
    orders["net_revenue"]
    - orders["rider_cost"]
    - orders["packaging_cost"]
)

orders["contribution_after_active_store_cost"] = (
    orders["contribution_before_store_cost"]
    - orders["night_store_cost_per_order"]
)

# --------------------------------------------------
# 9. ZERO-ORDER STORE-NIGHT COST
# --------------------------------------------------

zero_order_nights = store_nights[
    store_nights["is_zero_order_night"]
].copy()

zero_order_store_cost = zero_order_nights[
    "fixed_store_cost"
].sum()

total_night_store_cost = store_nights[
    "fixed_store_cost"
].sum()

active_store_night_cost = store_nights.loc[
    ~store_nights["is_zero_order_night"],
    "fixed_store_cost"
].sum()

# --------------------------------------------------
# 10. NIGHT VS DAY SUMMARY
# --------------------------------------------------

summary_rows = []

for band in ["Night", "Day"]:
    part = orders[orders["hour_band"] == band]

    order_count = len(part)
    revenue = part["net_revenue"].sum()
    rider_total = part["rider_cost"].sum()
    packaging_total = part["packaging_cost"].sum()
    before_store = part["contribution_before_store_cost"].sum()

    if band == "Night":
        store_cost = total_night_store_cost
    else:
        store_cost = 0.0

    total_contribution = before_store - store_cost

    summary_rows.append({
        "hour_band": band,
        "delivered_orders": order_count,
        "net_revenue": revenue,
        "rider_cost": rider_total,
        "packaging_cost": packaging_total,
        "night_store_fixed_cost": store_cost,
        "contribution_margin_total": total_contribution,
        "contribution_margin_per_order": (
            total_contribution / order_count if order_count else 0
        ),
        "contribution_margin_pct": (
            total_contribution / revenue * 100 if revenue else 0
        )
    })

summary = pd.DataFrame(summary_rows)

# --------------------------------------------------
# 11. CITY-WISE NIGHT PROFITABILITY
# --------------------------------------------------

city_order_economics = (
    orders.groupby(["city", "hour_band"])
    .agg(
        delivered_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        contribution_before_store_cost=(
            "contribution_before_store_cost", "sum"
        )
    )
    .reset_index()
)

city_fixed_cost = (
    store_nights.groupby("city")
    .agg(
        night_store_fixed_cost=("fixed_store_cost", "sum"),
        zero_order_store_nights=("is_zero_order_night", "sum")
    )
    .reset_index()
)

city_order_economics = city_order_economics.merge(
    city_fixed_cost,
    on="city",
    how="left"
)

city_order_economics["night_store_fixed_cost"] = np.where(
    city_order_economics["hour_band"] == "Night",
    city_order_economics["night_store_fixed_cost"].fillna(0),
    0
)

city_order_economics["contribution_margin_total"] = (
    city_order_economics["contribution_before_store_cost"]
    - city_order_economics["night_store_fixed_cost"]
)

city_order_economics["contribution_margin_per_order"] = (
    city_order_economics["contribution_margin_total"]
    / city_order_economics["delivered_orders"].replace(0, np.nan)
)

city_order_economics["contribution_margin_pct"] = (
    city_order_economics["contribution_margin_total"]
    / city_order_economics["net_revenue"].replace(0, np.nan)
    * 100
)

# --------------------------------------------------
# 12. STORE-NIGHT DETAIL
# --------------------------------------------------

store_nights["store_night_contribution_cost"] = (
    store_nights["fixed_store_cost"]
)

# --------------------------------------------------
# 13. SAVE OUTPUTS
# --------------------------------------------------

orders.to_csv(
    OUTPUT_DIR / "unit_economics_order_level.csv",
    index=False
)

summary.to_csv(
    OUTPUT_DIR / "night_day_unit_economics.csv",
    index=False
)

city_order_economics.to_csv(
    OUTPUT_DIR / "city_unit_economics.csv",
    index=False
)

store_nights.to_csv(
    OUTPUT_DIR / "store_night_cost_detail.csv",
    index=False
)

zero_order_nights.to_csv(
    REPORT_DIR / "zero_order_store_nights.csv",
    index=False
)

# --------------------------------------------------
# 14. VALIDATION REPORT
# --------------------------------------------------

total_contribution = (
    orders["contribution_before_store_cost"].sum()
    - total_night_store_cost
)

validation = [
    ("Analysis start date", str(LAUNCH_DATE.date())),
    ("Last observed order date", str(last_observed_date)),
    ("Delivered orders since launch", len(orders)),
    ("Unique order IDs", orders["order_id"].nunique()),
    ("Night delivered orders", int((orders["hour_band"] == "Night").sum())),
    ("Day delivered orders", int((orders["hour_band"] == "Day").sum())),
    ("Night-enabled stores", len(night_stores)),
    ("Observed calendar nights", len(night_dates)),
    ("Total night-enabled store-nights", len(store_nights)),
    ("Active store-nights", int((~store_nights["is_zero_order_night"]).sum())),
    ("Zero-order store-nights", len(zero_order_nights)),
    ("Active store-night fixed cost", round(active_store_night_cost, 2)),
    ("Zero-order store-night fixed cost", round(zero_order_store_cost, 2)),
    ("Total night store fixed cost", round(total_night_store_cost, 2)),
    ("Total contribution after all store costs", round(total_contribution, 2))
]

with open(
    REPORT_DIR / "unit_economics_validation.txt",
    "w",
    encoding="utf-8"
) as f:
    f.write("NIGHTOWL AI - UNIT ECONOMICS VALIDATION\n")
    f.write("=" * 48 + "\n")
    for metric, value in validation:
        f.write(f"{metric}: {value}\n")

# --------------------------------------------------
# 15. DISPLAY RESULTS
# --------------------------------------------------

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 180)

print("\n" + "=" * 65)
print("NIGHTOWL AI - UNIT ECONOMICS RESULTS")
print("=" * 65)

print("\nNIGHT VS DAY:")
print(summary.round(2).to_string(index=False))

print("\nCITY-WISE NIGHT PROFITABILITY:")
print(
    city_order_economics[
        city_order_economics["hour_band"] == "Night"
    ].round(2).to_string(index=False)
)

print("\nSTORE-NIGHT COST CHECK:")
print("Night-enabled stores:", len(night_stores))
print("Observed nights:", len(night_dates))
print("Total store-nights:", len(store_nights))
print("Zero-order store-nights:", len(zero_order_nights))
print("Total fixed store cost: ₹", round(total_night_store_cost, 2))
print("Zero-order store cost: ₹", round(zero_order_store_cost, 2))

print("\nTOTAL CONTRIBUTION AFTER ALL STORE COSTS: ₹",
      round(total_contribution, 2))

print("\nSaved files:")
print("- data/processed/unit_economics_order_level.csv")
print("- data/processed/night_day_unit_economics.csv")
print("- data/processed/city_unit_economics.csv")
print("- data/processed/store_night_cost_detail.csv")
print("- reports/zero_order_store_nights.csv")
print("- reports/unit_economics_validation.txt")

print("\nUNIT ECONOMICS COMPLETED SUCCESSFULLY.")
