# NIGHTOWL AI
### Midnight Commerce Intelligence Platform

**Beyond Orders. Into Midnight Profit.**

NIGHTOWL AI is a business analytics project developed for the Zippto Night Owl challenge. It evaluates whether late-night delivery operations are financially sustainable.

## Business Problem

Analyse orders placed between 00:00 and 04:00 IST to understand demand, revenue, delivery costs, refunds, contribution margins and customer behaviour.

## Technology Stack

- Python, Pandas and NumPy
- DuckDB SQL
- Streamlit and Plotly
- SciPy and Statsmodels
- Scikit-learn

## Project Modules

1. Data cleaning and quality validation
2. Transaction and refund reconciliation
3. Night vs Day unit economics
4. City-level profitability analysis
5. Twelve SQL business questions
6. Free-delivery experiment analysis
7. Interactive seven-tab Streamlit dashboard
8. M6 CFO recommendation memo
9. M7 AI judgment report

## Key Findings

- Cleaned delivered orders: 316,981
- Delivered orders since launch: 173,726
- Night orders since launch: 29,343
- Night order share: 16.89%
- Night contribution: INR -715,361
- Night contribution per order: INR -24.38
- Day contribution per order: INR 94.86
- Free delivery increased night orders per assigned user by 14.85%, but reduced contribution per assigned user.

**Recommendation:** Do not scale free delivery based on order growth alone.

## Dashboard Sections

- Executive Overview
- Night vs Day
- City Intelligence
- Hourly Analysis
- Refund & Delivery
- Experiment Results
- Data Quality

## Repository Structure

- `app.py` - Streamlit dashboard
- `src/` - Python analysis scripts
- `reports/` - Business and statistical reports
- `data/` - Local challenge datasets
- `requirements.txt` - Python dependencies

## Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Place the authorized challenge dataset in the expected local data directories, run the required data preparation scripts, and launch:

```bash
streamlit run app.py
```

## Important Notes

- Night is defined as 00:00 to 03:59 IST.
- Analysis period begins on 28 September 2026.
- Financial calculations use challenge-provided cost assumptions.
- Experiment analysis includes assigned customers with zero night orders.
- Raw and processed datasets are excluded from this repository.
- The dashboard requires locally prepared challenge data.

## Deliverables

Python source code, SQL analysis, data validation reports, experiment analysis, M6 CFO memo, M7 AI judgment report and Streamlit dashboard.

---

**NIGHTOWL AI | Beyond Orders. Into Midnight Profit.**