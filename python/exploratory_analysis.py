"""exploratory_analysis.py – Exploratory Data Analysis (EDA) for the retail dataset.

Produces:
  - outputs/reports/eda_report.txt       Detailed textual EDA summary
  - outputs/reports/eda_summary.csv      Tabular per-column statistics
  - outputs/charts/*.png                 Static matplotlib charts (no seaborn needed)

Run:
    python python/exploratory_analysis.py
"""

import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # headless backend – no display required
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
CHART_DIR = BASE_DIR / "outputs" / "charts"
REPORT_DIR = BASE_DIR / "outputs" / "reports"
CHART_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [EDA] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_data() -> pd.DataFrame:
    """Load the cleaned sales CSV."""
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {DATA_FILE}. "
            "Run data_cleaning.py first."
        )
    log.info("Loading cleaned data from %s", DATA_FILE)
    return pd.read_csv(DATA_FILE, parse_dates=["date"])


def describe_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Return a per-column descriptive statistics table."""
    rows = []
    for col in df.columns:
        series = df[col]
        dtype = str(series.dtype)
        n_missing = int(series.isna().sum())
        n_unique = int(series.nunique(dropna=True))
        row: dict = {
            "column": col,
            "dtype": dtype,
            "non_null_count": len(df) - n_missing,
            "missing_count": n_missing,
            "missing_pct": round(n_missing / len(df) * 100, 2),
            "unique_values": n_unique,
        }
        if pd.api.types.is_numeric_dtype(series):
            row.update({
                "min": round(float(series.min()), 4),
                "max": round(float(series.max()), 4),
                "mean": round(float(series.mean()), 4),
                "median": round(float(series.median()), 4),
                "std": round(float(series.std()), 4),
                "q25": round(float(series.quantile(0.25)), 4),
                "q75": round(float(series.quantile(0.75)), 4),
            })
        else:
            top_val = series.value_counts().idxmax() if n_unique > 0 else ""
            row.update({
                "min": "", "max": "", "mean": "", "median": "", "std": "",
                "q25": "", "q75": "",
                "top_value": str(top_val),
            })
        rows.append(row)
    return pd.DataFrame(rows)


def detect_outliers_iqr(series: pd.Series, label: str) -> dict:
    """Return IQR-based outlier statistics for a numeric series."""
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = series[(series < lower) | (series > upper)]
    return {
        "column": label,
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(iqr, 4),
        "lower_fence": round(lower, 4),
        "upper_fence": round(upper, 4),
        "outlier_count": len(outliers),
        "outlier_pct": round(len(outliers) / len(series) * 100, 2),
    }


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def chart_sales_distribution(df: pd.DataFrame) -> None:
    """Histogram of sales amount per transaction line."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    axes[0].hist(df["total amount"], bins=60, color="#1f77b4", edgecolor="white")
    axes[0].set_title("Distribution of Sales Amount per Line")
    axes[0].set_xlabel("Sales ($)")
    axes[0].set_ylabel("Frequency")
    axes[0].grid(axis="y", alpha=0.3)

    axes[1].hist(np.log1p(df["total amount"]), bins=60, color="#2ca02c", edgecolor="white")
    axes[1].set_title("Log-Transformed Sales Amount (log1p)")
    axes[1].set_xlabel("log(1 + Sales)")
    axes[1].set_ylabel("Frequency")
    axes[1].grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(CHART_DIR / "sales_distribution.png", dpi=150)
    plt.close()
    log.info("Saved sales_distribution.png")


def chart_profit_vs_sales(df: pd.DataFrame) -> None:
    """Scatter: profit vs sales coloured by category."""
    if "profit" not in df.columns:
        return
    categories = df["product category"].unique()
    color_map = dict(zip(categories, plt.cm.tab10.colors[:len(categories)]))

    fig, ax = plt.subplots(figsize=(10, 6))
    for cat in categories:
        sub = df[df["product category"] == cat]
        ax.scatter(sub["total amount"], sub["profit"], alpha=0.3, s=5,
                   label=cat, color=color_map[cat])
    ax.axhline(0, color="red", linewidth=0.8, linestyle="--")
    ax.set_title("Profit vs Sales Amount by Category")
    ax.set_xlabel("Sales ($)")
    ax.set_ylabel("Profit ($)")
    ax.legend(title="Category", fontsize=8)
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "profit_vs_sales.png", dpi=150)
    plt.close()
    log.info("Saved profit_vs_sales.png")


def chart_quarterly_trend(df: pd.DataFrame) -> None:
    """Bar chart of quarterly sales totals."""
    df2 = df.copy()
    df2["quarter_label"] = df2["date"].dt.year.astype(str) + " Q" + df2["date"].dt.quarter.astype(str)
    q_sales = df2.groupby("quarter_label")["total amount"].sum().sort_index()

    fig, ax = plt.subplots(figsize=(14, 5))
    bars = ax.bar(range(len(q_sales)), q_sales.values, color="#ff7f0e", edgecolor="white")
    ax.set_xticks(range(len(q_sales)))
    ax.set_xticklabels(q_sales.index, rotation=45, ha="right", fontsize=8)
    ax.set_title("Quarterly Sales Revenue (2011–2014)")
    ax.set_xlabel("Quarter")
    ax.set_ylabel("Total Sales ($)")
    ax.grid(axis="y", alpha=0.3)
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1000,
                f"${bar.get_height():,.0f}", ha="center", va="bottom", fontsize=6)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "quarterly_trend.png", dpi=150)
    plt.close()
    log.info("Saved quarterly_trend.png")


def chart_segment_sales(df: pd.DataFrame) -> None:
    """Pie chart of sales by customer segment."""
    if "segment" not in df.columns:
        return
    seg = df.groupby("segment")["total amount"].sum()
    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        seg.values, labels=seg.index, autopct="%1.1f%%",
        colors=["#1f77b4", "#ff7f0e", "#2ca02c"], startangle=140
    )
    ax.set_title("Sales Distribution by Customer Segment")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "segment_sales_pie.png", dpi=150)
    plt.close()
    log.info("Saved segment_sales_pie.png")


def chart_lowest_10_products(df: pd.DataFrame) -> None:
    """Horizontal bar chart of the 10 lowest-performing products by revenue."""
    bottom10 = (
        df.groupby("product name")["total amount"]
        .sum()
        .nsmallest(10)
        .sort_values()
    )
    fig, ax = plt.subplots(figsize=(11, 6))
    bottom10.plot(kind="barh", ax=ax, color="#d62728", edgecolor="white")
    ax.set_title("10 Lowest-Performing Products by Revenue")
    ax.set_xlabel("Total Sales ($)")
    ax.set_ylabel("Product Name")
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "lowest_10_products.png", dpi=150)
    plt.close()
    log.info("Saved lowest_10_products.png")


def chart_market_sales(df: pd.DataFrame) -> None:
    """Bar chart of sales by Market."""
    if "market" not in df.columns:
        return
    market = df.groupby("market")["total amount"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 5))
    market.plot(kind="bar", ax=ax, color="#9467bd", edgecolor="white", rot=30)
    ax.set_title("Sales Revenue by Market")
    ax.set_xlabel("Market")
    ax.set_ylabel("Total Sales ($)")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "market_sales.png", dpi=150)
    plt.close()
    log.info("Saved market_sales.png")


def chart_discount_vs_profit(df: pd.DataFrame) -> None:
    """Line chart: average profit margin at each discount level."""
    if "discount" not in df.columns or "profit" not in df.columns:
        return
    df2 = df.copy()
    df2["discount_bin"] = (df2["discount"] * 10).round() / 10
    grouped = df2.groupby("discount_bin").agg(
        avg_profit=("profit", "mean"),
        avg_sales=("total amount", "mean"),
        count=("total amount", "count"),
    ).reset_index()

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(grouped["discount_bin"], grouped["count"], width=0.04, alpha=0.3,
           color="#17becf", label="Order count")
    ax2 = ax.twinx()
    ax2.plot(grouped["discount_bin"], grouped["avg_profit"], "o-",
             color="#d62728", linewidth=2, label="Avg Profit ($)")
    ax.set_title("Order Count & Average Profit by Discount Level")
    ax.set_xlabel("Discount Rate")
    ax.set_ylabel("Number of Orders")
    ax2.set_ylabel("Average Profit ($)")
    ax.legend(loc="upper left")
    ax2.legend(loc="upper right")
    ax.grid(axis="y", alpha=0.2)
    plt.tight_layout()
    plt.savefig(CHART_DIR / "discount_vs_profit.png", dpi=150)
    plt.close()
    log.info("Saved discount_vs_profit.png")


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def build_text_report(df: pd.DataFrame, desc: pd.DataFrame,
                      outlier_rows: list[dict]) -> str:
    """Compose a human-readable EDA text report."""
    lines = [
        "=" * 60,
        "RETAIL SALES EXPLORATORY DATA ANALYSIS REPORT",
        f"Dataset: cleaned_sales_data.csv",
        f"Rows: {len(df):,}   Columns: {len(df.columns)}",
        "=" * 60,
        "",
        "DATE RANGE",
        f"  Earliest order: {df['date'].min().date()}",
        f"  Latest  order:  {df['date'].max().date()}",
        f"  Months covered: {df['date'].dt.to_period('M').nunique()}",
        "",
        "COLUMN OVERVIEW",
        f"  {'Column':<30} {'DType':<15} {'Missing':>8} {'Unique':>8}",
        "  " + "-" * 65,
    ]
    for _, r in desc.iterrows():
        lines.append(
            f"  {r['column']:<30} {r['dtype']:<15} {r['missing_count']:>8,} {r['unique_values']:>8,}"
        )

    lines += ["", "NUMERIC SUMMARY (key columns)"]
    for col in ["total amount", "quantity", "profit", "discount", "shipping cost"]:
        if col in df.columns:
            s = df[col].dropna()
            lines.append(
                f"  {col:<20} min={s.min():.2f}  max={s.max():.2f}  "
                f"mean={s.mean():.2f}  median={s.median():.2f}  std={s.std():.2f}"
            )

    lines += ["", "OUTLIER ANALYSIS (IQR method)"]
    for o in outlier_rows:
        lines.append(
            f"  {o['column']:<20} outliers={o['outlier_count']:,} ({o['outlier_pct']:.1f}%)"
            f"  fence=[{o['lower_fence']:.2f}, {o['upper_fence']:.2f}]"
        )

    lines += ["", "CATEGORICAL DISTRIBUTIONS"]
    for cat_col in ["product category", "segment", "market", "region", "ship mode"]:
        if cat_col not in df.columns:
            continue
        vc = df[cat_col].value_counts()
        lines.append(f"\n  {cat_col.upper()}:")
        for val, cnt in vc.items():
            pct = cnt / len(df) * 100
            lines.append(f"    {str(val):<35} {cnt:>7,}  ({pct:.1f}%)")

    lines += ["", "END OF EDA REPORT"]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    df = load_data()
    log.info("Dataset loaded: %d rows, %d cols", len(df), len(df.columns))

    # Descriptive stats
    desc = describe_dataframe(df)
    desc.to_csv(REPORT_DIR / "eda_summary.csv", index=False)
    log.info("Saved eda_summary.csv")

    # Outliers
    outlier_rows = []
    for col in ["total amount", "quantity", "profit", "discount", "shipping cost"]:
        if col in df.columns:
            outlier_rows.append(detect_outliers_iqr(df[col].dropna(), col))
    pd.DataFrame(outlier_rows).to_csv(REPORT_DIR / "outlier_analysis.csv", index=False)
    log.info("Saved outlier_analysis.csv")

    # Text report
    report_text = build_text_report(df, desc, outlier_rows)
    (REPORT_DIR / "eda_report.txt").write_text(report_text, encoding="utf-8")
    log.info("Saved eda_report.txt")
    print(report_text)

    # Charts
    chart_sales_distribution(df)
    chart_profit_vs_sales(df)
    chart_quarterly_trend(df)
    chart_segment_sales(df)
    chart_lowest_10_products(df)
    chart_market_sales(df)
    chart_discount_vs_profit(df)

    log.info("EDA complete. Charts saved to %s", CHART_DIR)


if __name__ == "__main__":
    main()
