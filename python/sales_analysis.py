"""sales_analysis.py – Complete KPI computation and aggregation (python/ module).

Delegates to top-level analysis.py and extends it with:
  - Lowest-performing products
  - YoY growth by category
  - Sub-category performance
  - Shipping analysis
  - Combined KPI summary report

Run:
    python python/sales_analysis.py
"""

import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis import compute_kpis, load_data  # re-use existing functions

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
REPORT_DIR = OUTPUT_DIR / "reports"
SUMMARY_DIR = OUTPUT_DIR / "summaries"
OUTPUT_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)
SUMMARY_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [ANALYSIS] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Extended analysis functions
# ---------------------------------------------------------------------------

def lowest_performing_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return the n products with the lowest total sales revenue."""
    agg_cols = {"total amount": "sum", "quantity": "sum", "transaction id": "nunique"}
    if "profit" in df.columns:
        agg_cols["profit"] = "sum"
    result = (
        df.groupby(["product category", "product name"], as_index=False)
        .agg(agg_cols)
        .rename(columns={"transaction id": "orders", "total amount": "total_sales"})
        .sort_values("total_sales", ascending=True)
        .head(n)
        .reset_index(drop=True)
    )
    result["sales_rank_bottom"] = range(1, len(result) + 1)
    return result


def yoy_category_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Year-over-year sales and profit growth by product category."""
    agg_cols = {"total amount": "sum", "transaction id": "nunique"}
    if "profit" in df.columns:
        agg_cols["profit"] = "sum"
    yearly = (
        df.groupby(["year", "product category"], as_index=False)
        .agg(agg_cols)
        .rename(columns={"transaction id": "orders", "total amount": "annual_sales"})
        .sort_values(["product category", "year"])
    )
    yearly["prev_year_sales"] = yearly.groupby("product category")["annual_sales"].shift(1)
    yearly["yoy_growth_pct"] = (
        (yearly["annual_sales"] - yearly["prev_year_sales"])
        / yearly["prev_year_sales"].replace(0, float("nan"))
        * 100
    ).round(2)
    return yearly


def subcategory_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Sales and profit breakdown by sub-category."""
    if "sub-category" not in df.columns:
        log.warning("'sub-category' column not found; skipping sub-category analysis.")
        return pd.DataFrame()
    agg_cols = {"total amount": "sum", "quantity": "sum", "transaction id": "nunique"}
    if "profit" in df.columns:
        agg_cols["profit"] = "sum"
    result = (
        df.groupby(["product category", "sub-category"], as_index=False)
        .agg(agg_cols)
        .rename(columns={"transaction id": "orders", "total amount": "total_sales"})
        .sort_values(["product category", "total_sales"], ascending=[True, False])
    )
    if "profit" in result.columns:
        result["profit_margin_pct"] = (
            result["profit"] / result["total_sales"] * 100
        ).round(2)
    return result


def shipping_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Average shipping days and cost by ship mode."""
    cols = ["ship mode", "total amount", "quantity"]
    if "shipping days" in df.columns:
        cols.append("shipping days")
    if "shipping cost" in df.columns:
        cols.append("shipping cost")
    agg_map = {"total amount": "sum", "quantity": "sum"}
    if "shipping days" in df.columns:
        agg_map["shipping days"] = "mean"
    if "shipping cost" in df.columns:
        agg_map["shipping cost"] = "mean"
    if "ship mode" not in df.columns:
        return pd.DataFrame()
    result = (
        df.groupby("ship mode", as_index=False)
        .agg(agg_map)
        .rename(columns={"total amount": "total_sales"})
        .sort_values("total_sales", ascending=False)
    )
    if "shipping days" in result.columns:
        result["shipping days"] = result["shipping days"].round(1)
    if "shipping cost" in result.columns:
        result["shipping cost"] = result["shipping cost"].round(2)
    return result


def monthly_growth_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly Sales Growth rate summary statistics."""
    monthly = (
        df.assign(year_month=df["date"].dt.to_period("M").astype(str))
        .groupby("year_month", as_index=False)["total amount"]
        .sum()
        .sort_values("year_month")
        .rename(columns={"total amount": "monthly_sales"})
    )
    monthly["mom_growth_pct"] = monthly["monthly_sales"].pct_change() * 100
    monthly["running_total"] = monthly["monthly_sales"].cumsum()
    return monthly.round(2)


# ---------------------------------------------------------------------------
# Full report builder
# ---------------------------------------------------------------------------

def build_kpi_report(kpis: dict, df: pd.DataFrame) -> str:
    """Compose a machine-readable KPI summary text report."""
    top10 = (
        df.groupby("product name")["total amount"]
        .sum()
        .nlargest(10)
        .reset_index()
        .rename(columns={"total amount": "total_sales"})
    )
    lines = [
        "=" * 60,
        "RETAIL SALES KPI SUMMARY REPORT",
        "=" * 60,
        "",
        "EXECUTIVE KPIs",
        f"  Total Revenue:         ${kpis['Total Revenue']:>14,.2f}",
        f"  Total Orders:          {kpis['Total Orders']:>14,}",
        f"  Unique Customers:      {kpis['Unique Customers']:>14,}",
        f"  Units Sold:            {kpis['Units Sold']:>14,}",
        f"  Average Order Value:   ${kpis['Average Order Value']:>14,.2f}",
        f"  Total Profit:          ${kpis['Total Profit']:>14,.2f}",
        f"  Profit Margin:         {kpis['Profit Margin (%)']:>14.2f}%",
        "",
        "TOP 10 PRODUCTS BY REVENUE",
        f"  {'Rank':<5} {'Product Name':<50} {'Revenue':>12}",
        "  " + "-" * 70,
    ]
    for i, row in top10.iterrows():
        lines.append(f"  {i + 1:<5} {row['product name']:<50} ${row['total_sales']:>12,.2f}")

    lines += ["", "END OF KPI REPORT"]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    df = load_data()
    log.info("Loaded %d rows from cleaned dataset.", len(df))

    # Ensure date-derived columns exist
    if "year" not in df.columns:
        df["year"] = df["date"].dt.year

    # Core KPIs
    kpis = compute_kpis(df)
    log.info("KPIs computed.")

    # Extended analyses
    bottom10 = lowest_performing_products(df, 10)
    bottom10.to_csv(OUTPUT_DIR / "bottom_10_products.csv", index=False)
    log.info("Saved bottom_10_products.csv (%d rows)", len(bottom10))

    yoy = yoy_category_analysis(df)
    yoy.to_csv(OUTPUT_DIR / "yoy_category_growth.csv", index=False)
    log.info("Saved yoy_category_growth.csv (%d rows)", len(yoy))

    subcat = subcategory_performance(df)
    if not subcat.empty:
        subcat.to_csv(OUTPUT_DIR / "subcategory_performance.csv", index=False)
        log.info("Saved subcategory_performance.csv (%d rows)", len(subcat))

    ship = shipping_analysis(df)
    if not ship.empty:
        ship.to_csv(OUTPUT_DIR / "shipping_analysis.csv", index=False)
        log.info("Saved shipping_analysis.csv (%d rows)", len(ship))

    monthly_growth = monthly_growth_summary(df)
    monthly_growth.to_csv(SUMMARY_DIR / "monthly_growth_summary.csv", index=False)
    log.info("Saved monthly_growth_summary.csv (%d months)", len(monthly_growth))

    # KPI text report
    report = build_kpi_report(kpis, df)
    (REPORT_DIR / "kpi_report.txt").write_text(report, encoding="utf-8")
    log.info("Saved kpi_report.txt")
    print(report)

    # Print bottom-10 summary
    print("\n--- LOWEST 10 PRODUCTS BY REVENUE ---")
    print(bottom10[["product name", "total_sales"]].to_string(index=False))

    # Print YoY growth
    print("\n--- YEAR-OVER-YEAR CATEGORY GROWTH ---")
    print(yoy.to_string(index=False))


if __name__ == "__main__":
    main()
