# Retail Sales Performance Dashboard (Project 1)

An end-to-end **Retail & E-Commerce Analytics** solution built with **Python** (`pandas`, `numpy`, `matplotlib`, `plotly`, `streamlit`), **Oracle SQL** (Star Schema DDL, Window Functions, Views), and **Power BI** (DAX, Power Query M, PBIX), reconciled across every layer to **0.0000% variance**.

---

## Project Introduction

This project demonstrates a complete data analytics pipeline for a global retail business operating across 7 international markets. It covers data ingestion, cleaning, dimensional modelling, SQL analytics, interactive dashboarding and automated testing — from raw CSV to business insight.

---

## Problem Statement

A global retailer needs a unified platform to monitor:
- Sales performance across markets, regions, and product categories
- Profitability and margin trends
- Top-performing and underperforming products
- Month-over-month and year-over-year growth trends
- Customer segment behaviour

---

## Objectives

1. Build a reliable, automated data cleaning pipeline
2. Compute verified KPIs matching SQL, Python, and Power BI results
3. Implement a star schema for Oracle OLAP queries
4. Create an interactive Streamlit dashboard with drill-down slicers
5. Generate static charts and analytical reports
6. Validate all calculations with automated tests (47 tests)

---

## Technologies Used

| Technology | Purpose |
|------------|---------|
| Python 3.15 | Data pipeline, analysis, dashboard |
| Pandas 3.1 | Data manipulation and aggregation |
| NumPy 2.5 | Numerical operations |
| Matplotlib 3.11 | Static chart generation |
| Plotly 7.1 | Interactive dashboard charts |
| Streamlit 1.67 | Web-based interactive dashboard |
| Oracle SQL | Star schema DDL, analytics, views |
| SQLite | Local SQL validation (Oracle-equivalent) |
| Power BI | BI dashboard (PBIX + DAX measures) |
| Python unittest | Automated test suite (47 tests) |

---

## Dataset Description

| Attribute | Value |
|-----------|-------|
| Source | Kaggle Global Superstore |
| File | `dataset/sales_data.csv` |
| Rows | 51,290 |
| Columns | 24 |
| Date Range | Jan 2011 – Dec 2014 (48 months) |
| Markets | US, EU, APAC, Africa, EMEA, LATAM, Canada |
| Categories | Technology, Furniture, Office Supplies |
| Missing Values | Postal Code only (41,296 non-US rows — by design) |
| Duplicates | 0 |
| Negative Sales | 0 |

---

## Project Architecture

```text
Raw CSV (dataset/sales_data.csv: 51,290 rows, $12,642,501.91)
   │
   ▼  data_cleaning.py  →  cleaned_sales_data.csv + star_schema/
   │
   ├──► python/exploratory_analysis.py   (EDA, 7 extra charts, outlier report)
   ├──► python/sales_analysis.py         (extended KPIs, bottom-10, YoY, sub-cat)
   ├──► python/validation.py             (20-check reconciliation report)
   │
   ├──► analysis.py + visualizations.py  (5 static charts, KPI/monthly/regional CSVs)
   │
   ├──► sql/01_ddl_star_schema.sql       (Oracle DDL: staging, dims, fact, indexes)
   ├──► sql/02_load_data.sql             (MERGE/INSERT star schema load)
   ├──► sql/03_data_validation.sql       (10 Oracle data quality checks)
   ├──► sql/04_sales_analysis.sql        (10 analytics queries: KPI, TOP 10, YoY)
   ├──► sql/05_window_functions.sql      (RANK, DENSE_RANK, LAG, LEAD, NTILE, etc.)
   ├──► sql/06_create_views.sql          (8 Oracle reporting views)
   ├──► sql/load_and_verify.py           (SQLite star schema verifier)
   │
   ├──► powerbi/ (measures.dax, power_query_transform.m, theme.json, guide, .pbix)
   │
   ├──► app.py                           (Streamlit interactive dashboard)
   │
   └──► tests/test_retail_pipeline.py    (47 automated tests, 10 test classes)
```

---

## Folder Structure

```text
shriram saini/                          # Project root
├── dataset/
│   ├── sales_data.csv                  # Raw Kaggle CSV (51,290 rows)
│   ├── cleaned_sales_data.csv          # Cleaned flat dataset
│   └── star_schema/
│       ├── dim_date.csv                (1,468 rows)
│       ├── dim_customer.csv            (1,590 rows)
│       ├── dim_product.csv             (10,768 rows)
│       ├── dim_geography.csv           (3,847 rows)
│       └── fact_sales.csv              (51,290 rows)
│
├── python/                             # NEW: modular Python sub-modules
│   ├── data_cleaning.py                (re-exports root module)
│   ├── exploratory_analysis.py         (EDA + 7 charts + outlier analysis)
│   ├── sales_analysis.py               (extended KPIs, YoY, sub-cat, bottom-10)
│   └── validation.py                   (20-check cross-layer reconciliation)
│
├── sql/
│   ├── 01_ddl_star_schema.sql          (Oracle DDL + indexes)
│   ├── 02_load_data.sql                (MERGE/INSERT staging→dims→fact)
│   ├── 03_data_validation.sql          (NEW: 10 Oracle quality checks)
│   ├── 04_sales_analysis.sql           (NEW: 10 analytics queries with CASE)
│   ├── 05_window_functions.sql         (NEW: RANK, DENSE_RANK, LAG, LEAD, NTILE)
│   ├── 06_create_views.sql             (NEW: 8 Oracle reporting views)
│   ├── fact_sales.ctl                  (SQL*Loader control file)
│   └── load_and_verify.py              (SQLite verification + Oracle loader)
│
├── powerbi/
│   ├── measures.dax                    (8 DAX measures with time intelligence)
│   ├── power_query_transform.m         (Power Query M script)
│   ├── theme.json                      (Executive colour theme)
│   ├── model_setup.tmdl               (Tabular model setup)
│   ├── POWERBI_DASHBOARD_GUIDE.md      (3-page dashboard build guide)
│   └── Retail_Sales_Performance.pbix   (Power BI workbook)
│
├── docs/
│   ├── KPI_definitions.md              (NEW: 14 formal KPI definitions)
│   ├── architecture.md                 (NEW: Mermaid ER + data flow diagram)
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.md
│   ├── insights_summary.md
│   └── demo_video_script.md
│
├── outputs/
│   ├── charts/                         (12 PNG charts)
│   ├── reports/                        (NEW: EDA, KPI, reconciliation TXT reports)
│   ├── summaries/                      (NEW: monthly growth CSV)
│   ├── kpi_summary.csv
│   ├── top_10_products.csv
│   ├── bottom_10_products.csv          (NEW)
│   ├── monthly_sales.csv
│   ├── regional_sales.csv
│   ├── category_sales.csv
│   ├── subcategory_performance.csv     (NEW)
│   ├── yoy_category_growth.csv         (NEW)
│   ├── shipping_analysis.csv           (NEW)
│   ├── segment_sales.csv
│   ├── top_customers.csv
│   ├── data_quality_report.txt
│   ├── data_quality_summary.csv
│   ├── sql_reconciliation.csv
│   └── reconciliation_detail.csv       (NEW)
│
├── notebooks/
│   └── retail_sales_analysis.ipynb
│
├── tests/
│   └── test_retail_pipeline.py         (47 tests across 10 test classes)
│
├── data_cleaning.py
├── analysis.py
├── visualizations.py
├── dashboard_logic.py
├── app.py
├── data_quality_report.py
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Installation Instructions

```powershell
# 1. Verify Python version (3.10+ required; 3.15 confirmed working)
python --version

# 2. Install required packages
pip install -r requirements.txt
```

---

## Python Execution Instructions

Run each step in order:

```powershell
# Step 1 – Clean the raw data and generate star schema CSVs
python data_cleaning.py

# Step 2 – Generate data quality report
python data_quality_report.py

# Step 3 – Core KPI analysis and CSV summaries
python analysis.py

# Step 4 – Static matplotlib charts
python visualizations.py

# Step 5 – Exploratory Data Analysis (EDA)
python python/exploratory_analysis.py

# Step 6 – Extended sales analysis (bottom-10, YoY, sub-category)
python python/sales_analysis.py

# Step 7 – Cross-layer reconciliation validation
python python/validation.py

# Step 8 – SQL star schema verification (SQLite)
python sql/load_and_verify.py --mode local

# Step 9 – Run all 47 automated tests
python -m unittest discover -s tests -v

# Step 10 – Launch interactive Streamlit dashboard
streamlit run app.py
```

---

## Oracle SQL Execution Instructions

> **Note:** Oracle Database must be installed and accessible. The project was designed for Oracle 19c / 21c / 23ai.

```sql
-- In SQL*Plus / SQLcl / SQL Developer, run in order:
@sql/01_ddl_star_schema.sql    -- Creates tables and indexes
@sql/02_load_data.sql          -- Loads star schema from staging
@sql/03_data_validation.sql    -- Validates row counts and data quality
@sql/04_sales_analysis.sql     -- Business analytics queries
@sql/05_window_functions.sql   -- Advanced window function analytics
@sql/06_create_views.sql       -- Creates 8 reporting views
```

For Oracle batch loading via Python:
```powershell
set ORACLE_USER=your_username
set ORACLE_PASSWORD=your_password
set ORACLE_DSN=localhost:1521/XEPDB1
pip install oracledb
python sql/load_and_verify.py --mode oracle
```

---

## Power BI Setup Instructions

1. Open **Power BI Desktop**
2. **Get Data → Text/CSV** → import all files from `dataset/star_schema/`
3. Create relationships as shown in `docs/architecture.md`
4. Paste DAX measures from `powerbi/measures.dax` into the model
5. Apply theme from `powerbi/theme.json`
6. Follow `powerbi/POWERBI_DASHBOARD_GUIDE.md` for the 3-page dashboard layout
7. The pre-built workbook is at `powerbi/Retail_Sales_Performance.pbix`

---

## KPI Definitions

See [`docs/KPI_definitions.md`](docs/KPI_definitions.md) for formal definitions of all 14 KPIs.

---

## Key Findings

| KPI | Value |
|-----|-------|
| Total Revenue | \$12,642,501.91 |
| Total Orders | 25,035 |
| Unique Customers | 1,590 |
| Units Sold | 178,312 |
| Average Order Value | \$504.99 |
| Total Profit | \$1,467,457.29 |
| Profit Margin | 11.61% |

**Top Product:** Apple Smart Phone, Full Size — \$86,935.78  
**Top Region:** Central — \$2,822,302.52 (22.3% of global sales)  
**Top Category by Revenue:** Technology — \$4,744,428  
**Highest Profit Margin Category:** Technology (~12%)

**Growth Trends:**
- All three categories showed consistent double-digit YoY growth 2011–2014
- Technology grew at ~26.5% YoY in 2014
- Furniture: 23.3% YoY; Office Supplies: 29.2% YoY in 2014

---

## Business Recommendations

1. **Invest in Technology** — highest revenue and consistent 24–27% YoY growth; expand smart phone product lines.
2. **Investigate low-margin Samsung Smart Phone (Cordless)** — negative profit despite \$48K revenue suggests discount abuse or return issues.
3. **Increase Canada market presence** — only 0.7% of orders with \$67K revenue; significant untapped potential.
4. **Promote Standard Class shipping** — 60% of orders; ensure SLA compliance to maintain customer satisfaction.
5. **Discount policy review** — IQR outlier analysis shows 8.1% of transactions have unusually high discounts (above 50%), often correlating with negative profit.
6. **Q4 sales spike strategy** — Monthly trend consistently shows Q4 peaks; plan inventory accordingly.

---

## Limitations

- Dataset covers 2011–2014 only; insights may not reflect current market conditions.
- `Postal Code` is missing for 41,296 non-US records (expected; non-US records do not use US Postal Code format).
- Oracle Database execution requires a locally installed Oracle instance.
- Seaborn is not installed in the sandbox environment (no network); charts use Matplotlib only.
- Power BI PBIX must be opened in Power BI Desktop for interactive use.

---

## Future Improvements

1. Add predictive sales forecasting using scikit-learn or Prophet.
2. Integrate real-time data via Oracle APEX or REST APIs.
3. Deploy Streamlit dashboard to Streamlit Cloud or Azure.
4. Add customer churn prediction model.
5. Build automated daily report emailing pipeline.
6. Add Jupyter notebook with full narrative analysis.
7. Implement CI/CD with GitHub Actions for automated test runs.

---

## Reconciliation & Acceptance Criteria

| Check | Requirement | Result | Status |
|-------|-------------|--------|--------|
| Row count (Raw vs Cleaned vs SQL) | Exact match | 51,290 / 51,290 / 51,290 | ✅ PASS |
| Total Sales accuracy | Within 0.1% | 0.0000% variance | ✅ PASS |
| KPI Cards | ≥ 5 KPIs | 7 KPIs | ✅ PASS |
| Interactive Slicers | ≥ 3 slicers | 5 slicers | ✅ PASS |
| Top-10 Products | Verified | Python = SQL = BI | ✅ PASS |
| Oracle SQL Scripts | 6 scripts required | 6 scripts provided | ✅ PASS |
| Automated Tests | Coverage required | 47 tests, 10 classes | ✅ PASS |

---

## Run Commands (Quick Reference)

```powershell
# Full pipeline in one block
python data_cleaning.py
python data_quality_report.py
python analysis.py
python visualizations.py
python python/exploratory_analysis.py
python python/sales_analysis.py
python python/validation.py
python sql/load_and_verify.py --mode local
python -m unittest discover -s tests -v
streamlit run app.py
```
