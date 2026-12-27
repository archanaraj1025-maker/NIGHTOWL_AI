
from pathlib import Path
import pandas as pd
import duckdb

# ============================================================
# NIGHTOWL AI
# M3 - 12 BUSINESS QUESTIONS AND SQL ANALYSIS
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw" / "source_files"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

# ============================================================
# 1. LOAD ALL DATASETS
# ============================================================

print("\nLoading datasets...")

orders = pd.read_csv(
    PROCESSED / "final_delivered_orders.csv"
)

customers = pd.read_csv(
    RAW / "customers.csv"
)

assignments = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

raw_orders = pd.read_csv(
    RAW / "orders.csv"
)

economics = pd.read_csv(
    PROCESSED / "unit_economics_order_level.csv"
)

store_nights = pd.read_csv(
    PROCESSED / "store_night_cost_detail.csv"
)

city_economics = pd.read_csv(
    PROCESSED / "city_unit_economics.csv"
)

reconciliation = pd.read_csv(
    REPORTS / "final_transaction_reconciliation.csv"
)

# ============================================================
# 2. CLEAN AND VALIDATE DATA TYPES
# ============================================================

def convert_bool(series):
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )


orders["since_launch"] = convert_bool(
    orders["since_launch"]
)

economics["since_launch"] = convert_bool(
    economics["since_launch"]
)

orders["order_date_ist"] = pd.to_datetime(
    orders["order_date_ist"],
    errors="coerce"
)

economics["order_date_ist"] = pd.to_datetime(
    economics["order_date_ist"],
    errors="coerce"
)

for col in [
    "gmv",
    "refund_gmv",
    "net_gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "order_hour_ist"
]:
    orders[col] = pd.to_numeric(
        orders[col],
        errors="coerce"
    )

# Validation
if orders["order_id"].duplicated().any():
    raise ValueError(
        "Duplicate order IDs found in final delivered dataset."
    )

if orders["order_date_ist"].isna().any():
    raise ValueError(
        "Invalid order dates found in final delivered dataset."
    )

if orders["hour_band"].isna().any():
    raise ValueError(
        "Missing hour_band values found."
    )

if not set(orders["hour_band"].unique()).issubset(
    {"Night", "Day"}
):
    raise ValueError(
        "Unexpected hour_band values found."
    )

# Check assignment uniqueness
if assignments["customer_id"].duplicated().any():
    raise ValueError(
        "Duplicate customer assignments found."
    )

# ============================================================
# 3. DUCKDB CONNECTION
# ============================================================

con = duckdb.connect(
    database=":memory:"
)

con.register("orders", orders)
con.register("customers", customers)
con.register("assignments", assignments)
con.register("raw_orders", raw_orders)
con.register("economics", economics)
con.register("store_nights", store_nights)
con.register("city_economics", city_economics)
con.register("reconciliation", reconciliation)

# ============================================================
# 4. DEFINE ALL 12 BUSINESS QUESTION QUERIES
# ============================================================

queries = {}

# ------------------------------------------------------------
# Q1 - CLEANED DELIVERED ORDERS
# All 16 weeks
# ------------------------------------------------------------

queries["Q1"] = """
SELECT
    COUNT(*) AS cleaned_delivered_orders,
    COUNT(DISTINCT order_id) AS unique_order_ids
FROM orders;
"""

# ------------------------------------------------------------
# Q2 - NET GMV BY CITY SINCE LAUNCH
# ------------------------------------------------------------

queries["Q2"] = """
SELECT
    city,

    ROUND(
        SUM(gmv + COALESCE(refund_gmv, 0)),
        2
    ) AS net_gmv_inr,

    COUNT(*) AS delivered_orders

FROM orders

WHERE since_launch = TRUE

GROUP BY city

ORDER BY net_gmv_inr DESC;
"""

# ------------------------------------------------------------
# Q3 - NIGHT ORDER SHARE
# ------------------------------------------------------------

queries["Q3"] = """
SELECT

    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE hour_band = 'Night'
    ) AS night_orders,

    COUNT(*) FILTER (
        WHERE hour_band = 'Day'
    ) AS day_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE hour_band = 'Night'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_share_pct

FROM orders

WHERE since_launch = TRUE;
"""

# ------------------------------------------------------------
# Q4 - AVERAGE ORDER VALUE
# ------------------------------------------------------------

queries["Q4"] = """
SELECT

    hour_band,

    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(gmv),
        2
    ) AS average_gmv_per_order,

    ROUND(
        SUM(gmv),
        2
    ) AS total_gmv

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY
    CASE
        WHEN hour_band = 'Night' THEN 1
        ELSE 2
    END;
"""

# ------------------------------------------------------------
# Q5 - ON-TIME DELIVERY PERCENTAGE
# ------------------------------------------------------------

queries["Q5"] = """
SELECT

    hour_band,

    COUNT(*) AS total_delivered_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes IS NOT NULL
          AND promised_minutes IS NOT NULL
    ) AS orders_with_timing_data,

    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_pct_all_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(
            COUNT(*) FILTER (
                WHERE delivered_minutes IS NOT NULL
                  AND promised_minutes IS NOT NULL
            ),
            0
        ),
        2
    ) AS on_time_pct_timing_available

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY
    CASE
        WHEN hour_band = 'Night' THEN 1
        ELSE 2
    END;
"""

# ------------------------------------------------------------
# Q6 - CONTRIBUTION MARGIN PER ORDER
# Includes all night-enabled store-night costs.
# ------------------------------------------------------------

queries["Q6"] = """
WITH order_cost AS (

    SELECT

        hour_band,

        COUNT(*) AS delivered_orders,

        SUM(
            contribution_before_store_cost
        ) AS contribution_before_store_cost

    FROM economics

    WHERE since_launch = TRUE

    GROUP BY hour_band

),

fixed_cost AS (

    SELECT

        SUM(fixed_store_cost)
        AS total_night_store_cost

    FROM store_nights

)

SELECT

    o.hour_band,

    o.delivered_orders,

    ROUND(
        o.contribution_before_store_cost
        -
        CASE
            WHEN o.hour_band = 'Night'
            THEN f.total_night_store_cost
            ELSE 0
        END,
        2
    ) AS contribution_margin_total,

    ROUND(
        (
            o.contribution_before_store_cost
            -
            CASE
                WHEN o.hour_band = 'Night'
                THEN f.total_night_store_cost
                ELSE 0
            END
        ) / NULLIF(o.delivered_orders, 0),
        2
    ) AS contribution_margin_per_order

FROM order_cost o

CROSS JOIN fixed_cost f

ORDER BY
    CASE
        WHEN o.hour_band = 'Night' THEN 1
        ELSE 2
    END;
"""

# ------------------------------------------------------------
# Q7 - WORST CITY FOR NIGHT CONTRIBUTION
# ------------------------------------------------------------

queries["Q7"] = """
SELECT

    city,

    delivered_orders,

    ROUND(
        contribution_margin_total,
        2
    ) AS night_contribution_total,

    ROUND(
        contribution_margin_per_order,
        2
    ) AS night_contribution_per_order

FROM city_economics

WHERE hour_band = 'Night'

ORDER BY contribution_margin_per_order ASC

LIMIT 1;
"""

# ------------------------------------------------------------
# Q8 - NIGHT REPEAT RATE
# ------------------------------------------------------------

queries["Q8"] = """
WITH customer_night_orders AS (

    SELECT

        customer_id,

        COUNT(*) AS night_orders

    FROM orders

    WHERE since_launch = TRUE
      AND hour_band = 'Night'

    GROUP BY customer_id

)

SELECT

    COUNT(*) AS customers_with_night_orders,

    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_night_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_repeat_rate_pct

FROM customer_night_orders;
"""

# ------------------------------------------------------------
# Q9 - REFUND RATE
# ------------------------------------------------------------

queries["Q9"] = """
SELECT

    hour_band,

    ROUND(
        SUM(gmv),
        2
    ) AS original_gmv,

    ROUND(
        SUM(
            ABS(COALESCE(refund_gmv, 0))
        ),
        2
    ) AS refunded_gmv,

    ROUND(
        100.0 * SUM(
            ABS(COALESCE(refund_gmv, 0))
        ) / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_pct

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY
    CASE
        WHEN hour_band = 'Night' THEN 1
        ELSE 2
    END;
"""

# ------------------------------------------------------------
# Q10 - DUPLICATE ROWS REMOVED
# Dynamically reads reconciliation report.
# ------------------------------------------------------------

queries["Q10"] = """
WITH metrics AS (

    SELECT

        MAX(
            CASE
                WHEN Metric = 'Exact duplicate rows removed'
                THEN CAST(Value AS INTEGER)
            END
        ) AS exact_duplicate_rows,

        MAX(
            CASE
                WHEN Metric = 'Repeated business rows removed'
                THEN CAST(Value AS INTEGER)
            END
        ) AS repeated_business_rows

    FROM reconciliation

)

SELECT

    exact_duplicate_rows,

    repeated_business_rows,

    exact_duplicate_rows
        + repeated_business_rows
        AS total_duplicate_rows_removed

FROM metrics;
"""

# ------------------------------------------------------------
# Q11 - RAW UTC TIMESTAMP ROWS
# ------------------------------------------------------------

queries["Q11"] = """
SELECT

    COUNT(*) FILTER (
        WHERE UPPER(
            TRIM(CAST(created_at AS VARCHAR))
        ) LIKE '%Z'
    ) AS raw_utc_timestamp_rows,

    COUNT(*) AS total_raw_rows

FROM raw_orders;
"""

# ------------------------------------------------------------
# Q12 - EXPERIMENT ANALYSIS
# Night orders per assigned user.
# Zero-order users are included.
# ------------------------------------------------------------

queries["Q12"] = """
WITH night_orders_per_customer AS (

    SELECT

        customer_id,

        COUNT(*) AS night_orders

    FROM orders

    WHERE since_launch = TRUE
      AND hour_band = 'Night'

    GROUP BY customer_id

),

assigned_users AS (

    SELECT

        a.customer_id,

        a.experiment_group,

        COALESCE(
            n.night_orders,
            0
        ) AS night_orders

    FROM assignments a

    LEFT JOIN night_orders_per_customer n

        ON a.customer_id = n.customer_id

),

group_results AS (

    SELECT

        experiment_group,

        COUNT(*) AS assigned_users,

        SUM(night_orders) AS total_night_orders,

        AVG(night_orders)
            AS night_orders_per_assigned_user

    FROM assigned_users

    GROUP BY experiment_group

),

pivoted AS (

    SELECT

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN assigned_users
            END
        ) AS free_delivery_users,

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN total_night_orders
            END
        ) AS free_delivery_night_orders,

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN night_orders_per_assigned_user
            END
        ) AS free_delivery_orders_per_user,

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN assigned_users
            END
        ) AS control_users,

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN total_night_orders
            END
        ) AS control_night_orders,

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN night_orders_per_assigned_user
            END
        ) AS control_orders_per_user

    FROM group_results

)

SELECT

    free_delivery_users,

    free_delivery_night_orders,

    ROUND(
        free_delivery_orders_per_user,
        4
    ) AS free_delivery_orders_per_user,

    control_users,

    control_night_orders,

    ROUND(
        control_orders_per_user,
        4
    ) AS control_orders_per_user,

    ROUND(
        100.0 * (
            free_delivery_orders_per_user
            - control_orders_per_user
        ) / NULLIF(control_orders_per_user, 0),
        2
    ) AS lift_pct

FROM pivoted;
"""

# ============================================================
# 5. EXECUTE ALL QUERIES
# ============================================================

print("\n" + "=" * 70)
print("NIGHTOWL AI - EXECUTING 12 BUSINESS QUESTIONS")
print("=" * 70)

answer_tables = []
query_results = {}

for question, sql in queries.items():

    print("\n" + "-" * 65)
    print(f"{question} RESULT")
    print("-" * 65)

    result = con.execute(sql).df()

    query_results[question] = result.copy()

    print(result.to_string(index=False))

    # Save individual answer CSV
    result.to_csv(
        REPORTS / f"{question.lower()}_answer.csv",
        index=False
    )

    # Add question ID for combined answer table
    combined_result = result.copy()
    combined_result.insert(0, "question", question)

    answer_tables.append(combined_result)

# ============================================================
# 6. SAVE COMBINED ANSWER CSV
# ============================================================

combined_answers = pd.concat(
    answer_tables,
    ignore_index=True,
    sort=False
)

combined_answers.to_csv(
    REPORTS / "12_business_questions_answers.csv",
    index=False
)

# ============================================================
# 7. SAVE ALL REPRODUCIBLE SQL QUERIES
# ============================================================

with open(
    REPORTS / "12_business_questions_queries.sql",
    "w",
    encoding="utf-8"
) as file:

    for question, sql in queries.items():

        file.write("\n")
        file.write("-- " + question + "\n")
        file.write(sql)
        file.write("\n")

# ============================================================
# 8. DATA VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("DATA VALIDATION")
print("=" * 70)

all_orders = len(orders)

unique_orders = orders["order_id"].nunique()

launch_orders = int(
    orders["since_launch"].sum()
)

night_orders = int(
    (
        orders["since_launch"]
        & (orders["hour_band"] == "Night")
    ).sum()
)

day_orders = int(
    (
        orders["since_launch"]
        & (orders["hour_band"] == "Day")
    ).sum()
)

assigned_users = assignments["customer_id"].nunique()

question_count = len(queries)

print("All cleaned delivered orders:", all_orders)
print("Unique order IDs:", unique_orders)
print("Since-launch orders:", launch_orders)
print("Night orders:", night_orders)
print("Day orders:", day_orders)
print("Experiment assigned users:", assigned_users)
print("SQL questions executed:", question_count)

if all_orders != unique_orders:
    raise ValueError("Order uniqueness validation failed.")

if launch_orders != night_orders + day_orders:
    raise ValueError("Night and day order count mismatch.")

if question_count != 12:
    raise ValueError("Not all 12 SQL questions were executed.")

# ============================================================
# 9. SAVE SQL VALIDATION REPORT
# ============================================================

validation_lines = [
    "NIGHTOWL AI - M3 SQL ANALYSIS VALIDATION",
    "=" * 55,
    f"All cleaned delivered orders: {all_orders}",
    f"Unique order IDs: {unique_orders}",
    f"Since-launch orders: {launch_orders}",
    f"Night orders since launch: {night_orders}",
    f"Day orders since launch: {day_orders}",
    f"Experiment assigned users: {assigned_users}",
    f"SQL questions executed: {question_count}",
    "Order uniqueness check: PASSED",
    "Night/day reconciliation check: PASSED",
    "All SQL query outputs generated successfully."
]

with open(
    REPORTS / "sql_analysis_validation.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write("\n".join(validation_lines))

# ============================================================
# 10. FINAL OUTPUT
# ============================================================

print("\n" + "=" * 70)
print("M3 - SQL ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)

print("\nGenerated files:")

print("1. reports/12_business_questions_answers.csv")
print("2. reports/12_business_questions_queries.sql")
print("3. reports/sql_analysis_validation.txt")

for i in range(1, 13):
    print(f"4. reports/q{i}_answer.csv")

print("\nAll 12 business questions completed.")

con.close()
