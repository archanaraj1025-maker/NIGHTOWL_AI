
from pathlib import Path
import pandas as pd
import re

# ==========================================================
# NIGHTOWL AI - DATA QUALITY AUDIT
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw" / "source_files"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

CSV_FILES = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
]

report = []
issue_rows = []


def add_line(value=""):
    report.append(str(value))


def find_columns(columns, keywords):
    return [
        col for col in columns
        if any(word in col.lower() for word in keywords)
    ]


def normalize_city(value):
    if pd.isna(value):
        return ""

    value = str(value).strip().lower()
    value = re.sub(r"[^a-z0-9 ]", "", value)
    value = re.sub(r"\s+", " ", value)

    return value


def log_issue(filename, issue, column, count, details):
    issue_rows.append({
        "file": filename,
        "issue": issue,
        "column": column,
        "affected_rows": int(count),
        "details": str(details)
    })


add_line("=" * 75)
add_line("NIGHTOWL AI - DATA QUALITY AUDIT")
add_line("=" * 75)
add_line("Raw data is read-only. No original files are modified.")
add_line("")


for filename in CSV_FILES:

    file_path = RAW_DIR / filename

    if not file_path.exists():
        add_line(f"\nFILE NOT FOUND: {filename}")
        continue

    add_line("\n" + "=" * 75)
    add_line(f"FILE: {filename}")
    add_line("=" * 75)

    try:
        df = pd.read_csv(file_path, low_memory=False)
    except Exception as error:
        add_line(f"ERROR READING FILE: {error}")
        continue

    add_line(f"Total rows: {len(df):,}")
    add_line(f"Total columns: {len(df.columns)}")
    add_line(f"Exact duplicate rows: {df.duplicated().sum():,}")

    # ------------------------------------------------------
    # 1. COLUMN INFORMATION
    # ------------------------------------------------------

    add_line("\nCOLUMN NAMES AND DATA TYPES:")

    for col in df.columns:
        add_line(f"{col}: {df[col].dtype}")

    # ------------------------------------------------------
    # 2. MISSING VALUES
    # ------------------------------------------------------

    add_line("\nMISSING VALUES:")

    missing = df.isna().sum()

    if missing.sum() == 0:
        add_line("No missing values found.")

    else:
        for col, count in missing.items():

            if count > 0:
                percentage = count / len(df) * 100

                add_line(
                    f"{col}: {count:,} ({percentage:.2f}%)"
                )

                log_issue(
                    filename,
                    "Missing values",
                    col,
                    count,
                    f"{percentage:.2f}% missing"
                )

    # ------------------------------------------------------
    # 3. EXACT DUPLICATE ROWS
    # ------------------------------------------------------

    exact_duplicates = int(df.duplicated().sum())

    if exact_duplicates > 0:
        log_issue(
            filename,
            "Exact duplicate rows",
            "All columns",
            exact_duplicates,
            "Identical complete records"
        )

    # ------------------------------------------------------
    # 4. DUPLICATE IDENTIFIER CHECK
    # ------------------------------------------------------

    id_columns = find_columns(
        df.columns,
        [
            "order_id",
            "customer_id",
            "store_id",
            "rider_id",
            "assignment_id"
        ]
    )

    add_line("\nIDENTIFIER CHECK:")

    if not id_columns:
        add_line("No recognised identifier column found.")

    for col in id_columns:

        duplicate_count = int(df[col].duplicated().sum())

        add_line(
            f"{col}: {duplicate_count:,} repeated values"
        )

        if duplicate_count > 0:
            log_issue(
                filename,
                "Repeated identifier",
                col,
                duplicate_count,
                "Requires business-rule review; not automatically deleted"
            )

    # ------------------------------------------------------
    # 5. CITY SPELLING AND FORMATTING CHECK
    # ------------------------------------------------------

    city_columns = find_columns(df.columns, ["city"])

    add_line("\nCITY CHECK:")

    if not city_columns:
        add_line("No city column found.")

    for col in city_columns:

        values = df[col].dropna().astype(str).str.strip()

        add_line(
            f"{col}: {values.nunique()} distinct raw values"
        )

        variants = {}

        for value in values.unique():

            key = normalize_city(value)

            variants.setdefault(key, set()).add(value)

        possible_variants = {
            key: sorted(names)
            for key, names in variants.items()
            if len(names) > 1
        }

        if possible_variants:

            add_line("Possible spelling/format variations:")

            for key, names in possible_variants.items():

                add_line(f"{key}: {names}")

                log_issue(
                    filename,
                    "Possible city variation",
                    col,
                    len(names),
                    names
                )

        else:
            add_line("No obvious formatting variations found.")

    # ------------------------------------------------------
    # 6. TIMESTAMP CHECK - MIXED TIMEZONE SAFE
    # ------------------------------------------------------

    time_columns = find_columns(
        df.columns,
        [
            "timestamp",
            "created_at",
            "delivered_at",
            "updated_at",
            "date",
            "time"
        ]
    )

    add_line("\nTIMESTAMP CHECK:")

    if not time_columns:
        add_line("No timestamp-like columns found.")

    for col in time_columns:

        values = df[col].dropna().astype(str).str.strip()

        utc_mask = values.str.contains(
            r"(?:Z$|[+-]00:00$)",
            case=False,
            regex=True
        )

        timezone_mask = values.str.contains(
            r"(?:Z$|[+-]\d{2}:?\d{2}$)",
            case=False,
            regex=True
        )

        utc_count = int(utc_mask.sum())
        timezone_count = int(timezone_mask.sum())

        # utc=True safely parses mixed timezone values.
        # This is an audit operation, not final IST conversion.
        parsed = pd.to_datetime(
            values,
            errors="coerce",
            format="mixed",
            utc=True
        )

        invalid_count = int(parsed.isna().sum())

        add_line(f"\nColumn: {col}")
        add_line(f"Non-null values: {len(values):,}")
        add_line(f"Explicit UTC markers: {utc_count:,}")
        add_line(f"Timezone-marked values: {timezone_count:,}")
        add_line(f"Unparsed values: {invalid_count:,}")
        add_line(f"Sample values: {values.head(3).tolist()}")

        if utc_count > 0:
            log_issue(
                filename,
                "Explicit UTC timestamps",
                col,
                utc_count,
                "Values marked Z or +00:00"
            )

        if invalid_count > 0:
            log_issue(
                filename,
                "Unparsed timestamps",
                col,
                invalid_count,
                "Review timestamp format"
            )

    # ------------------------------------------------------
    # 7. STATUS AND ORDER TYPE CHECK
    # ------------------------------------------------------

    status_columns = find_columns(
        df.columns,
        ["status", "type", "order_type"]
    )

    add_line("\nSTATUS AND TYPE CHECK:")

    for col in status_columns:

        add_line(f"\n{col} value counts:")

        counts = df[col].value_counts(
            dropna=False
        ).head(30)

        for value, count in counts.items():
            add_line(f"{value}: {count:,}")

    # ------------------------------------------------------
    # 8. POSSIBLE TEST ORDER CHECK
    # ------------------------------------------------------

    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    add_line("\nPOSSIBLE TEST/DUMMY RECORD CHECK:")

    test_found = False

    for col in text_columns:

        mask = df[col].astype(str).str.contains(
            r"\b(test|dummy|sandbox|sample)\b",
            case=False,
            na=False,
            regex=True
        )

        count = int(mask.sum())

        if count > 0:

            test_found = True

            add_line(f"{col}: {count:,} possible matches")

            log_issue(
                filename,
                "Possible test/dummy records",
                col,
                count,
                "Keyword match; requires verification"
            )

    if not test_found:
        add_line("No test/dummy keyword matches detected.")

    # ------------------------------------------------------
    # 9. NEGATIVE NUMERIC VALUES
    # ------------------------------------------------------

    numeric_columns = df.select_dtypes(
        include=["number"]
    ).columns

    add_line("\nNEGATIVE NUMERIC VALUES:")

    negative_found = False

    for col in numeric_columns:

        count = int((df[col] < 0).sum())

        if count > 0:

            negative_found = True

            add_line(f"{col}: {count:,} negative values")

            log_issue(
                filename,
                "Negative numeric values",
                col,
                count,
                "May represent refunds or adjustments; preserve pending verification"
            )

    if not negative_found:
        add_line("No negative numeric values found.")

    # ------------------------------------------------------
    # 10. SAMPLE RECORDS
    # ------------------------------------------------------

    add_line("\nFIRST THREE SAMPLE RECORDS:")
    add_line(df.head(3).to_string(index=False))


# ==========================================================
# SAVE REPORTS
# ==========================================================

report_path = REPORT_DIR / "data_quality_audit.txt"

report_path.write_text(
    "\n".join(report),
    encoding="utf-8"
)

issue_path = REPORT_DIR / "data_quality_issues.csv"

pd.DataFrame(
    issue_rows,
    columns=[
        "file",
        "issue",
        "column",
        "affected_rows",
        "details"
    ]
).to_csv(
    issue_path,
    index=False
)


# ==========================================================
# FINAL SUMMARY
# ==========================================================

print("\n" + "=" * 65)
print("NIGHTOWL AI - DATA QUALITY AUDIT COMPLETED")
print("=" * 65)

print(f"Text report: {report_path}")
print(f"Issue log:   {issue_path}")

print(f"Potential issue entries: {len(issue_rows):,}")

print("\nRaw dataset files were NOT modified.")
print("No rows were deleted.")
