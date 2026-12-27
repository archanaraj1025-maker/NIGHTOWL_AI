
from pathlib import Path
import numpy as np
import pandas as pd

from scipy import stats

# ============================================================
# NIGHTOWL AI
# M4 - EXPERIMENT ANALYSIS
# Free Delivery vs Control
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

RAW = ROOT / "data" / "raw" / "source_files"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

RANDOM_SEED = 42
BOOTSTRAP_ITERATIONS = 2000

# ============================================================
# 1. LOAD DATA
# ============================================================

print("\nLoading experiment datasets...")

orders = pd.read_csv(
    PROCESSED / "final_delivered_orders.csv"
)

economics = pd.read_csv(
    PROCESSED / "unit_economics_order_level.csv"
)

customers = pd.read_csv(
    RAW / "customers.csv"
)

assignments = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

# ============================================================
# 2. VALIDATE REQUIRED COLUMNS
# ============================================================

required_order_columns = [
    "order_id",
    "customer_id",
    "hour_band",
    "since_launch",
    "gmv",
    "refund_gmv",
    "discount",
    "delivery_fee"
]

required_economics_columns = [
    "order_id",
    "contribution_before_store_cost"
]

required_assignment_columns = [
    "customer_id",
    "experiment_group"
]

required_customer_columns = [
    "customer_id",
    "city"
]

for col in required_order_columns:
    if col not in orders.columns:
        raise ValueError(
            f"Missing column in orders dataset: {col}"
        )

for col in required_economics_columns:
    if col not in economics.columns:
        raise ValueError(
            f"Missing column in economics dataset: {col}"
        )

for col in required_assignment_columns:
    if col not in assignments.columns:
        raise ValueError(
            f"Missing column in assignments dataset: {col}"
        )

for col in required_customer_columns:
    if col not in customers.columns:
        raise ValueError(
            f"Missing column in customers dataset: {col}"
        )

# ============================================================
# 3. DATA TYPE CLEANING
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

for col in [
    "gmv",
    "refund_gmv",
    "discount",
    "delivery_fee"
]:
    orders[col] = pd.to_numeric(
        orders[col],
        errors="coerce"
    ).fillna(0)

economics["contribution_before_store_cost"] = (
    pd.to_numeric(
        economics["contribution_before_store_cost"],
        errors="coerce"
    )
)

# ============================================================
# 4. FILTER SINCE-LAUNCH NIGHT ORDERS
# ============================================================

night_orders = orders[
    (orders["since_launch"] == True)
    & (orders["hour_band"] == "Night")
].copy()

print(
    "Since-launch night orders:",
    len(night_orders)
)

# ============================================================
# 5. CALCULATE ORDER-LEVEL REVENUE
# ============================================================

# Net revenue:
# 22% gross margin on goods after discount and refunds
# + delivery fee actually recorded on the order.

night_orders["net_revenue"] = (
    0.22
    * (
        night_orders["gmv"]
        + night_orders["refund_gmv"]
        - night_orders["discount"]
    )
    + night_orders["delivery_fee"]
)

# Join order-level contribution economics.
night_orders = night_orders.merge(
    economics[
        [
            "order_id",
            "contribution_before_store_cost"
        ]
    ],
    on="order_id",
    how="left",
    validate="one_to_one"
)

if night_orders[
    "contribution_before_store_cost"
].isna().any():

    missing = int(
        night_orders[
            "contribution_before_store_cost"
        ].isna().sum()
    )

    raise ValueError(
        f"{missing} night orders are missing contribution data."
    )

# ============================================================
# 6. PREPARE ASSIGNED CUSTOMER POPULATION
# ============================================================

assignments["experiment_group"] = (
    assignments["experiment_group"]
    .astype(str)
    .str.strip()
    .str.lower()
)

valid_groups = {"free_delivery", "control"}

actual_groups = set(
    assignments["experiment_group"].unique()
)

if actual_groups != valid_groups:
    raise ValueError(
        "Unexpected experiment groups found: "
        f"{actual_groups}"
    )

if assignments["customer_id"].duplicated().any():
    raise ValueError(
        "Duplicate customer assignments found."
    )

if assignments["customer_id"].isna().any():
    raise ValueError(
        "Missing customer IDs in experiment assignments."
    )

# Only assigned customers are included.
assigned_customers = assignments.merge(
    customers[
        ["customer_id", "city"]
    ],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

# ============================================================
# 7. AGGREGATE NIGHT OUTCOMES BY CUSTOMER
# ============================================================

customer_outcomes = (
    night_orders
    .groupby("customer_id")
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_net_revenue=("net_revenue", "sum"),
        night_contribution=(
            "contribution_before_store_cost",
            "sum"
        )
    )
    .reset_index()
)

# LEFT JOIN ensures users with zero night orders remain.
experiment = assigned_customers.merge(
    customer_outcomes,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

outcome_columns = [
    "night_orders",
    "night_gmv",
    "night_net_revenue",
    "night_contribution"
]

experiment[outcome_columns] = (
    experiment[outcome_columns].fillna(0)
)

experiment["night_customer"] = (
    experiment["night_orders"] > 0
).astype(int)

experiment["repeat_night_customer"] = (
    experiment["night_orders"] >= 2
).astype(int)

# Save customer-level experiment dataset.
experiment.to_csv(
    REPORTS / "experiment_customer_level.csv",
    index=False
)

# ============================================================
# 8. GROUP-LEVEL METRICS
# ============================================================

summary = (
    experiment
    .groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "nunique"),
        customers_with_night_orders=(
            "night_customer",
            "sum"
        ),
        repeat_night_customers=(
            "repeat_night_customer",
            "sum"
        ),
        total_night_orders=("night_orders", "sum"),
        total_night_gmv=("night_gmv", "sum"),
        total_net_revenue=(
            "night_net_revenue",
            "sum"
        ),
        total_contribution=(
            "night_contribution",
            "sum"
        )
    )
    .reset_index()
)

summary["night_conversion_pct"] = (
    100
    * summary["customers_with_night_orders"]
    / summary["assigned_users"]
)

summary["repeat_rate_among_assigned_pct"] = (
    100
    * summary["repeat_night_customers"]
    / summary["assigned_users"]
)

summary["night_orders_per_assigned_user"] = (
    summary["total_night_orders"]
    / summary["assigned_users"]
)

summary["night_gmv_per_assigned_user"] = (
    summary["total_night_gmv"]
    / summary["assigned_users"]
)

summary["net_revenue_per_assigned_user"] = (
    summary["total_net_revenue"]
    / summary["assigned_users"]
)

summary["contribution_per_assigned_user"] = (
    summary["total_contribution"]
    / summary["assigned_users"]
)

summary["average_night_order_value"] = (
    summary["total_night_gmv"]
    / summary["total_night_orders"].replace(0, np.nan)
)

summary["contribution_per_night_order"] = (
    summary["total_contribution"]
    / summary["total_night_orders"].replace(0, np.nan)
)

summary.to_csv(
    REPORTS / "experiment_group_summary.csv",
    index=False
)

print("\nGROUP-LEVEL EXPERIMENT RESULTS")
print("=" * 70)

print(
    summary.round(4).to_string(index=False)
)

# ============================================================
# 9. PREPARE GROUP ARRAYS
# ============================================================

free = experiment[
    experiment["experiment_group"] == "free_delivery"
].copy()

control = experiment[
    experiment["experiment_group"] == "control"
].copy()

if len(free) == 0 or len(control) == 0:
    raise ValueError(
        "One or both experiment groups have no users."
    )

# ============================================================
# 10. BOOTSTRAP CONFIDENCE INTERVAL
# ============================================================

rng = np.random.default_rng(RANDOM_SEED)


def bootstrap_difference(
    treatment_values,
    control_values,
    iterations=BOOTSTRAP_ITERATIONS
):
    """
    Customer-level bootstrap.
    Returns treatment minus control difference
    and 95% percentile confidence interval.
    """

    treatment_values = np.asarray(
        treatment_values,
        dtype=float
    )

    control_values = np.asarray(
        control_values,
        dtype=float
    )

    differences = np.empty(iterations)

    for i in range(iterations):

        treatment_sample = rng.choice(
            treatment_values,
            size=len(treatment_values),
            replace=True
        )

        control_sample = rng.choice(
            control_values,
            size=len(control_values),
            replace=True
        )

        differences[i] = (
            treatment_sample.mean()
            - control_sample.mean()
        )

    lower, upper = np.percentile(
        differences,
        [2.5, 97.5]
    )

    observed_difference = (
        treatment_values.mean()
        - control_values.mean()
    )

    return (
        observed_difference,
        lower,
        upper
    )


# ============================================================
# 11. STATISTICAL TESTS
# ============================================================

metrics = {
    "night_orders_per_user": "night_orders",
    "night_conversion": "night_customer",
    "night_gmv_per_user": "night_gmv",
    "net_revenue_per_user": "night_net_revenue",
    "contribution_per_user": "night_contribution"
}

test_results = []

for metric_name, column in metrics.items():

    treatment_values = free[column].to_numpy(
        dtype=float
    )

    control_values = control[column].to_numpy(
        dtype=float
    )

    # Welch's independent samples t-test.
    welch_result = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False,
        nan_policy="omit"
    )

    # Mann-Whitney U test.
    mann_result = stats.mannwhitneyu(
        treatment_values,
        control_values,
        alternative="two-sided"
    )

    difference, ci_lower, ci_upper = (
        bootstrap_difference(
            treatment_values,
            control_values
        )
    )

    treatment_mean = treatment_values.mean()
    control_mean = control_values.mean()

    if control_mean != 0:
        relative_lift_pct = (
            100 * difference / abs(control_mean)
        )
    else:
        relative_lift_pct = np.nan

    test_results.append({
        "metric": metric_name,
        "free_delivery_mean": treatment_mean,
        "control_mean": control_mean,
        "absolute_difference": difference,
        "relative_lift_pct": relative_lift_pct,
        "ci_95_lower": ci_lower,
        "ci_95_upper": ci_upper,
        "welch_t_statistic": welch_result.statistic,
        "welch_p_value": welch_result.pvalue,
        "mann_whitney_p_value": mann_result.pvalue,
        "welch_significant_at_5pct": (
            welch_result.pvalue < 0.05
        ),
        "bootstrap_ci_excludes_zero": (
            ci_lower > 0 or ci_upper < 0
        )
    })

tests = pd.DataFrame(test_results)

tests.to_csv(
    REPORTS / "experiment_statistical_tests.csv",
    index=False
)

print("\nSTATISTICAL TEST RESULTS")
print("=" * 70)

print(
    tests.round(6).to_string(index=False)
)

# ============================================================
# 12. CITY RANDOMIZATION BALANCE CHECK
# ============================================================

city_balance = pd.crosstab(
    experiment["city"].fillna("Unknown"),
    experiment["experiment_group"]
)

for group in ["free_delivery", "control"]:
    if group not in city_balance.columns:
        city_balance[group] = 0

city_balance = city_balance[
    ["free_delivery", "control"]
]

chi2, city_p_value, dof, expected = (
    stats.chi2_contingency(city_balance)
)

city_balance_output = city_balance.reset_index()

city_balance_output.to_csv(
    REPORTS / "experiment_city_balance.csv",
    index=False
)

print("\nCITY RANDOMIZATION BALANCE")
print("=" * 70)

print(city_balance_output.to_string(index=False))

print(
    f"\nCity balance chi-square p-value: "
    f"{city_p_value:.6f}"
)

# ============================================================
# 13. EXPERIMENT INTERPRETATION
# ============================================================

night_order_test = tests[
    tests["metric"] == "night_orders_per_user"
].iloc[0]

conversion_test = tests[
    tests["metric"] == "night_conversion"
].iloc[0]

revenue_test = tests[
    tests["metric"] == "net_revenue_per_user"
].iloc[0]

contribution_test = tests[
    tests["metric"] == "contribution_per_user"
].iloc[0]

order_lift = night_order_test["relative_lift_pct"]

order_significant = (
    night_order_test["welch_p_value"] < 0.05
    and night_order_test["bootstrap_ci_excludes_zero"]
)

conversion_significant = (
    conversion_test["welch_p_value"] < 0.05
    and conversion_test["bootstrap_ci_excludes_zero"]
)

contribution_positive = (
    contribution_test["absolute_difference"] > 0
)

if order_significant and contribution_positive:
    recommendation = (
        "PROMISING: Free delivery increased night orders "
        "with a positive contribution difference per assigned user. "
        "Review operational costs and validate before scaling."
    )

elif order_significant and not contribution_positive:
    recommendation = (
        "CAUTION: Free delivery increased night orders, "
        "but contribution per assigned user did not improve. "
        "Do not scale based on order lift alone."
    )

elif not order_significant:
    recommendation = (
        "INCONCLUSIVE: The observed night-order difference "
        "is not statistically significant at the 5% level. "
        "Collect more evidence before making a rollout decision."
    )

else:
    recommendation = (
        "REVIEW: Results need further business and statistical "
        "investigation before rollout."
    )

# ============================================================
# 14. SAVE BUSINESS INTERPRETATION
# ============================================================

interpretation = [
    "NIGHTOWL AI - M4 EXPERIMENT ANALYSIS",
    "=" * 60,
    "",
    "EXPERIMENT GROUPS",
    f"Free Delivery users: {len(free)}",
    f"Control users: {len(control)}",
    "",
    "NIGHT ORDER RESULTS",
    f"Observed night-order lift: {order_lift:.2f}%",
    f"Night-order Welch p-value: "
    f"{night_order_test['welch_p_value']:.6f}",
    f"Night-order 95% CI: "
    f"[{night_order_test['ci_95_lower']:.6f}, "
    f"{night_order_test['ci_95_upper']:.6f}]",
    f"Night-order statistically significant: "
    f"{order_significant}",
    "",
    "CONVERSION",
    f"Conversion difference: "
    f"{conversion_test['absolute_difference']:.6f}",
    f"Conversion Welch p-value: "
    f"{conversion_test['welch_p_value']:.6f}",
    f"Conversion statistically significant: "
    f"{conversion_significant}",
    "",
    "FINANCIAL IMPACT",
    f"Net revenue difference per assigned user: "
    f"INR {revenue_test['absolute_difference']:.4f}",
    f"Contribution difference per assigned user: "
    f"INR {contribution_test['absolute_difference']:.4f}",
    f"Contribution Welch p-value: "
    f"{contribution_test['welch_p_value']:.6f}",
    "",
    "RANDOMIZATION BALANCE",
    f"City balance chi-square p-value: "
    f"{city_p_value:.6f}",
    "",
    "BUSINESS RECOMMENDATION",
    recommendation,
    "",
    "IMPORTANT NOTES",
    "- Zero-night-order assigned users are included.",
    "- Analysis uses customer-level observations.",
    "- Confidence intervals use customer-level bootstrap.",
    "- Welch and Mann-Whitney tests compare assigned groups.",
    "- Contribution is before fixed night store costs.",
    "- Shared fixed store costs are not allocated to experiment groups.",
    "- Statistical significance does not by itself prove profitability.",
    "- Results assume assignment groups were randomized as designed."
]

with open(
    REPORTS / "experiment_interpretation.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write("\n".join(interpretation))

# ============================================================
# 15. VALIDATION
# ============================================================

if len(experiment) != len(assignments):
    raise ValueError(
        "Experiment population does not match assignment count."
    )

if experiment["customer_id"].duplicated().any():
    raise ValueError(
        "Duplicate customers found in experiment analysis."
    )

if experiment[outcome_columns].isna().any().any():
    raise ValueError(
        "Missing customer-level outcome values found."
    )

if int(experiment["night_orders"].sum()) != len(night_orders):
    raise ValueError(
        "Customer-level night orders do not match order-level count."
    )

validation_lines = [
    "NIGHTOWL AI - M4 EXPERIMENT VALIDATION",
    "=" * 55,
    f"Assigned customers: {len(experiment)}",
    f"Free Delivery customers: {len(free)}",
    f"Control customers: {len(control)}",
    f"Night orders analyzed: {len(night_orders)}",
    f"Customer-level rows: {len(experiment)}",
    "Zero-order users included: YES",
    "Customer uniqueness check: PASSED",
    "Assignment population check: PASSED",
    "Night order reconciliation check: PASSED",
    "Statistical tests completed: YES",
    "Bootstrap confidence intervals generated: YES",
    "City balance test completed: YES",
    "M4 experiment analysis completed successfully."
]

with open(
    REPORTS / "experiment_validation.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write("\n".join(validation_lines))

# ============================================================
# 16. FINAL OUTPUT
# ============================================================

print("\n" + "=" * 70)
print("M4 - EXPERIMENT ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)

print("\nBUSINESS RECOMMENDATION:")
print(recommendation)

print("\nGENERATED FILES:")

output_files = [
    "experiment_customer_level.csv",
    "experiment_group_summary.csv",
    "experiment_statistical_tests.csv",
    "experiment_city_balance.csv",
    "experiment_interpretation.txt",
    "experiment_validation.txt"
]

for filename in output_files:
    print(f"reports/{filename}")

print("\nM4 VALIDATION:")
print("Assigned population:", len(experiment))
print("Night orders:", len(night_orders))
print("Statistical metrics:", len(tests))
print("All validation checks passed.")

print("\nM4 COMPLETED.")

