
from pathlib import Path
import json
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw" / "source_files"
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

report = []

def add(text=""):
    report.append(str(text))

add("NIGHTOWL AI - DATA INVENTORY")
add("=" * 60)

# Inspect every CSV file
csv_files = sorted(DATA_DIR.glob("*.csv"))

for file_path in csv_files:
    add(f"\nFILE: {file_path.name}")
    add("-" * 60)

    try:
        df = pd.read_csv(file_path, low_memory=False)

        add(f"Rows: {len(df):,}")
        add(f"Columns: {len(df.columns)}")
        add(f"Duplicate rows: {df.duplicated().sum():,}")

        add("\nCOLUMN NAMES:")
        for col in df.columns:
            add(f"- {col}")

        add("\nDATA TYPES:")
        add(df.dtypes.to_string())

        add("\nMISSING VALUES:")
        missing = df.isnull().sum()
        missing = missing[missing > 0]
        add(missing.to_string() if len(missing) else "No missing values")

        add("\nSAMPLE RECORDS (first 2 rows):")
        add(df.head(2).to_string(index=False))

    except Exception as error:
        add(f"ERROR: {error}")

# Inspect cost assumptions
json_path = DATA_DIR / "cost_sheet.json"
add("\n\nCOST SHEET")
add("=" * 60)

with open(json_path, "r", encoding="utf-8") as f:
    cost_data = json.load(f)

add(json.dumps(cost_data, indent=4))

# Inspect challenge questions and README
for filename in ["questions.md", "README.md"]:
    path = DATA_DIR / filename
    add(f"\n\n{filename}")
    add("=" * 60)
    add(path.read_text(encoding="utf-8"))

# Save report
output_file = REPORT_DIR / "data_inventory.txt"
output_file.write_text("\n".join(report), encoding="utf-8")

print("\nDATA INSPECTION COMPLETED")
print(f"CSV files inspected: {len(csv_files)}")
print(f"Report saved at: {output_file}")

print("\nCSV SUMMARY:")
for file_path in csv_files:
    df = pd.read_csv(file_path, low_memory=False)
    print(f"{file_path.name}: {len(df):,} rows x {len(df.columns)} columns")

print("\nNext: Open reports/data_inventory.txt")
