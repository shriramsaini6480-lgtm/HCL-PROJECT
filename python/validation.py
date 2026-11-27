"""validation.py – Cross-layer data validation and reconciliation.

Validates:
  1. Row counts (raw CSV, cleaned CSV, star schema fact table)
  2. Total sales accuracy within 0.1% tolerance
  3. KPI calculations (top-10 ranking, monthly totals, regional totals)
  4. Python vs SQL (SQLite) result agreement
  5. Generates reconciliation report

Run:
    python python/validation.py
"""

import logging
import sqlite3
import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

RAW_FILE   = BASE_DIR / "dataset" / "sales_data.csv"
CLEAN_FILE = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
STAR_DIR   = BASE_DIR / "dataset" / "star_schema"
OUTPUT_DIR = BASE_DIR / "outputs"
REPORT_DIR = OUTPUT_DIR / "reports"
OUTPUT_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

TOLERANCE_PCT = 0.1  # 0.1 % maximum allowed variance

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [VALIDATION] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_raw() -> pd.DataFrame:
    return pd.read_csv(RAW_FILE, encoding="latin1")


def load_clean() -> pd.DataFrame:
    return pd.read_csv(CLEAN_FILE, parse_dates=["date"])


def load_star() -> dict[str, pd.DataFrame]:
    tables = ["dim_date", "dim_customer", "dim_product", "dim_geography", "fact_sales"]
    frames = {}
    for name in tables:
        path = STAR_DIR / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Star schema CSV missing: {path}. Run data_cleaning.py first.")
        frames[name] = pd.read_csv(path, keep_default_na=False)
    return frames


def load_sqlite(frames: dict[str, pd.DataFrame]) -> sqlite3.Connection:
    """Load all star-schema frames into an in-memory SQLite database."""
    conn = sqlite3.connect(":memory:")
    for name, df in frames.items():
        df.to_sql(name, conn, if_exists="replace", index=False)
    return conn


# ---------------------------------------------------------------------------
# Reconciliation checks
# ---------------------------------------------------------------------------

def _diff_pct(a: float, b: float) -> float:
    if a == 0:
        return 0.0
    return abs(a - b) / abs(a) * 100


def check_row_counts(raw: pd.DataFrame, clean: pd.DataFrame, fact: pd.DataFrame) -> list[dict]:
    checks = []
    checks.append({
        "check": "Row count – Raw CSV",
        "expected": len(raw),
        "actual": len(raw),
        "diff": 0,
        "diff_pct": 0.0,
        "status": "PASS",
    })
    diff = len(raw) - len(clean)
    checks.append({
        "check": "Row count – Cleaned CSV vs Raw",
        "expected": len(raw),
        "actual": len(clean),
        "diff": diff,
        "diff_pct": round(_diff_pct(len(raw), len(clean)), 4),
        "status": "PASS" if diff == 0 else "REVIEW",
    })
    diff2 = len(raw) - len(fact)
    checks.append({
        "check": "Row count – Fact CSV vs Raw",
        "expected": len(raw),
        "actual": len(fact),
        "diff": diff2,
        "diff_pct": round(_diff_pct(len(raw), len(fact)), 4),
        "status": "PASS" if diff2 == 0 else "REVIEW",
    })
    return checks


def check_sales_totals(raw: pd.DataFrame, clean: pd.DataFrame, fact: pd.DataFrame,
                       conn: sqlite3.Connection) -> list[dict]:
    raw_sales = float(pd.to_numeric(raw["Sales"], errors="coerce").sum())
    clean_sales = float(clean["total amount"].sum())
    fact_sales = float(fact["sales_amount"].sum())
    sql_sales = float(
        pd.read_sql_query("SELECT ROUND(SUM(sales_amount),2) FROM fact_sales", conn)
        .iloc[0, 0]
    )

    results = []
    for label, value in [
        ("Cleaned CSV vs Raw CSV", clean_sales),
        ("Fact CSV vs Raw CSV", fact_sales),
        ("SQLite Star Schema vs Raw CSV", sql_sales),
    ]:
        diff = _diff_pct(raw_sales, value)
        results.append({
            "check": f"Total Sales – {label}",
            "source_value": round(raw_sales, 2),
            "comparison_value": round(value, 2),
            "diff_pct": round(diff, 4),
            "status": "PASS" if diff <= TOLERANCE_PCT else "FAIL",
        })
    return results


def check_top10_products(clean: pd.DataFrame, conn: sqlite3.Connection) -> list[dict]:
    """Verify top-10 product ranking agrees between Python and SQL."""
    py_top = (
        clean.groupby("product name")["total amount"]
        .sum()
        .nlargest(10)
        .reset_index()
        .rename(columns={"total amount": "py_sales"})
    )
    sql_top = pd.read_sql_query(
        """
        SELECT p.product_name, ROUND(SUM(f.sales_amount), 2) AS sql_sales
        FROM fact_sales f
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY p.product_name
        ORDER BY sql_sales DESC
        LIMIT 10
        """,
        conn,
    )
    merged = py_top.merge(sql_top, left_on="product name", right_on="product_name", how="inner")
    matched = len(merged)
    checks = [{
        "check": "Top-10 Products – Python vs SQL name match",
        "expected": 10,
        "actual": matched,
        "diff": 10 - matched,
        "diff_pct": round((10 - matched) / 10 * 100, 2),
        "status": "PASS" if matched == 10 else "PARTIAL",
    }]
    # Verify sales values match within tolerance for matched products
    for _, row in merged.iterrows():
        diff = _diff_pct(row["py_sales"], row["sql_sales"])
        checks.append({
            "check": f"Top-10 Sales Value – {row['product name'][:40]}",
            "expected": round(row["py_sales"], 2),
            "actual": round(row["sql_sales"], 2),
            "diff_pct": round(diff, 4),
            "status": "PASS" if diff <= TOLERANCE_PCT else "FAIL",
        })
    return checks


def check_monthly_totals(clean: pd.DataFrame, conn: sqlite3.Connection) -> list[dict]:
    """Spot-check monthly sales totals (first and last month)."""
    py_monthly = (
        clean.assign(ym=clean["date"].dt.to_period("M").astype(str))
        .groupby("ym")["total amount"]
        .sum()
        .sort_index()
    )
    sql_monthly = pd.read_sql_query(
        """
        SELECT d.year_month, ROUND(SUM(f.sales_amount), 2) AS monthly_sales
        FROM fact_sales f
        JOIN dim_date d ON f.order_date_key = d.date_key
        GROUP BY d.year_month
        ORDER BY d.year_month
        """,
        conn,
    ).set_index("year_month")["monthly_sales"]

    checks = []
    for ym in [py_monthly.index[0], py_monthly.index[-1]]:
        py_val = round(float(py_monthly.loc[ym]), 2)
        sql_val = round(float(sql_monthly.loc[ym]), 2) if ym in sql_monthly.index else 0.0
        diff = _diff_pct(py_val, sql_val)
        checks.append({
            "check": f"Monthly Sales {ym} – Python vs SQL",
            "expected": py_val,
            "actual": sql_val,
            "diff_pct": round(diff, 4),
            "status": "PASS" if diff <= TOLERANCE_PCT else "FAIL",
        })
    return checks


def check_regional_totals(clean: pd.DataFrame, conn: sqlite3.Connection) -> list[dict]:
    """Spot-check regional sales totals (top region)."""
    if "region" not in clean.columns:
        return []
    py_region = clean.groupby("region")["total amount"].sum().idxmax()
    py_val = round(float(clean.groupby("region")["total amount"].sum().max()), 2)
    sql_region = pd.read_sql_query(
        """
        SELECT g.region, ROUND(SUM(f.sales_amount), 2) AS total_sales
        FROM fact_sales f
        JOIN dim_geography g ON f.geography_key = g.geography_key
        GROUP BY g.region
        ORDER BY total_sales DESC
        LIMIT 1
        """,
        conn,
    )
    sql_val = round(float(sql_region.iloc[0]["total_sales"]), 2)
    diff = _diff_pct(py_val, sql_val)
    return [{
        "check": f"Top Region Sales ({py_region}) – Python vs SQL",
        "expected": py_val,
        "actual": sql_val,
        "diff_pct": round(diff, 4),
        "status": "PASS" if diff <= TOLERANCE_PCT else "FAIL",
    }]


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def build_reconciliation_report(
    row_checks: list[dict],
    sales_checks: list[dict],
    top10_checks: list[dict],
    monthly_checks: list[dict],
    regional_checks: list[dict],
) -> str:
    all_checks = row_checks + sales_checks + top10_checks + monthly_checks + regional_checks
    total = len(all_checks)
    passed = sum(1 for c in all_checks if c.get("status") == "PASS")
    failed = total - passed

    lines = [
        "=" * 70,
        "CROSS-LAYER RECONCILIATION REPORT",
        f"Total checks: {total}   PASSED: {passed}   FAILED/REVIEW: {failed}",
        "=" * 70,
        "",
        "ROW COUNT CHECKS",
        f"  {'Check':<45} {'Expected':>10} {'Actual':>10} {'Diff%':>8} {'Status'}",
        "  " + "-" * 85,
    ]
    for c in row_checks:
        lines.append(
            f"  {c['check']:<45} {c['expected']:>10,} {c['actual']:>10,} "
            f"{c['diff_pct']:>7.4f}% {c['status']}"
        )

    lines += ["", "TOTAL SALES ACCURACY CHECKS"]
    lines.append(f"  {'Check':<50} {'Source':>12} {'Actual':>12} {'Diff%':>8} {'Status'}")
    lines.append("  " + "-" * 90)
    for c in sales_checks:
        lines.append(
            f"  {c['check']:<50} {c['source_value']:>12,.2f} {c['comparison_value']:>12,.2f} "
            f"{c['diff_pct']:>7.4f}% {c['status']}"
        )

    lines += ["", "TOP-10 PRODUCT RANKING CHECKS (Python vs SQL)"]
    for c in top10_checks[:1]:  # Just the count match check
        lines.append(f"  {c['check']}: {c['actual']}/10 names matched → {c['status']}")

    lines += ["", "MONTHLY SALES SPOT CHECKS"]
    for c in monthly_checks:
        lines.append(
            f"  {c['check']:<50} py={c['expected']:,.2f} sql={c['actual']:,.2f} "
            f"diff={c['diff_pct']:.4f}% → {c['status']}"
        )

    lines += ["", "REGIONAL SALES SPOT CHECKS"]
    for c in regional_checks:
        lines.append(
            f"  {c['check']:<50} py={c['expected']:,.2f} sql={c['actual']:,.2f} "
            f"diff={c['diff_pct']:.4f}% → {c['status']}"
        )

    lines += ["", f"OVERALL RESULT: {'ALL PASSED ✓' if failed == 0 else f'{failed} ISSUE(S) FOUND'}"]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    log.info("Loading data layers …")
    raw   = load_raw()
    clean = load_clean()
    star  = load_star()
    fact  = star["fact_sales"]
    conn  = load_sqlite(star)

    log.info("Running row count checks …")
    row_checks = check_row_counts(raw, clean, fact)

    log.info("Running sales total checks …")
    sales_checks = check_sales_totals(raw, clean, fact, conn)

    log.info("Running top-10 product checks …")
    top10_checks = check_top10_products(clean, conn)

    log.info("Running monthly total checks …")
    monthly_checks = check_monthly_totals(clean, conn)

    log.info("Running regional total checks …")
    regional_checks = check_regional_totals(clean, conn)

    conn.close()

    report = build_reconciliation_report(
        row_checks, sales_checks, top10_checks, monthly_checks, regional_checks
    )
    out_path = REPORT_DIR / "reconciliation_report.txt"
    out_path.write_text(report, encoding="utf-8")
    log.info("Saved %s", out_path)
    print(report)

    # CSV for dashboard/Power BI
    all_checks = row_checks + sales_checks + regional_checks + monthly_checks
    pd.DataFrame(all_checks).to_csv(OUTPUT_DIR / "reconciliation_detail.csv", index=False)
    log.info("Saved reconciliation_detail.csv")


if __name__ == "__main__":
    main()
