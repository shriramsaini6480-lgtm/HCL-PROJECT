"""Enhanced automated test suite for the Retail Sales Performance Dashboard.

Covers all 10 required test areas:
  1.  Dataset loading
  2.  Missing value handling
  3.  Duplicate detection and removal
  4.  Date validation
  5.  Sales calculations
  6.  Order calculations
  7.  Top-10 product ranking
  8.  Monthly sales aggregation
  9.  Regional sales aggregation
 10.  Reconciliation calculations

Run:
    python -m unittest discover -s tests -v
    -- or --
    python tests/test_retail_pipeline.py
"""

from datetime import date
from pathlib import Path
import sqlite3
import tempfile
import unittest

import pandas as pd
import sys

# Allow imports from project root
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from analysis import compute_kpis
from dashboard_logic import (
    apply_dashboard_filters,
    compute_dashboard_kpis,
    get_monthly_trend,
    get_top_products,
)
from data_cleaning import clean_sales_dataframe, export_star_schema


# ---------------------------------------------------------------------------
# Shared sample DataFrame factory
# ---------------------------------------------------------------------------

def _make_sample_raw() -> pd.DataFrame:
    """Return a minimal but representative raw DataFrame matching the CSV schema."""
    return pd.DataFrame([
        # Row 0: Valid DD-MM-YYYY date
        {
            "Row ID": 1, "Order ID": "ORD-1", "Order Date": "31-07-2012",
            "Ship Date": "02-08-2012", "Customer ID": "C-1",
            "Customer Name": "Alice", "Segment": "Consumer",
            "Market": "US", "Region": "East", "Country": "United States",
            "State": "New York", "City": "New York City", "Postal Code": "10024",
            "Product ID": "P-1", "Category": "Technology", "Sub-Category": "Phones",
            "Product Name": "Smart Phone A", "Sales": 200.0, "Quantity": 2,
            "Discount": 0.0, "Profit": 50.0, "Shipping Cost": 10.0,
            "Ship Mode": "Second Class", "Order Priority": "High",
        },
        # Row 1: Exact duplicate → should be dropped
        {
            "Row ID": 1, "Order ID": "ORD-1", "Order Date": "31-07-2012",
            "Ship Date": "02-08-2012", "Customer ID": "C-1",
            "Customer Name": "Alice", "Segment": "Consumer",
            "Market": "US", "Region": "East", "Country": "United States",
            "State": "New York", "City": "New York City", "Postal Code": "10024",
            "Product ID": "P-1", "Category": "Technology", "Sub-Category": "Phones",
            "Product Name": "Smart Phone A", "Sales": 200.0, "Quantity": 2,
            "Discount": 0.0, "Profit": 50.0, "Shipping Cost": 10.0,
            "Ship Mode": "Second Class", "Order Priority": "High",
        },
        # Row 2: Null customer ID → should be dropped
        {
            "Row ID": 2, "Order ID": "ORD-2", "Order Date": "2013-02-15",
            "Ship Date": "2013-02-17", "Customer ID": None,
            "Customer Name": "Bob", "Segment": "Corporate",
            "Market": "EU", "Region": "Central", "Country": "Germany",
            "State": "Berlin", "City": "Berlin", "Postal Code": None,
            "Product ID": "P-2", "Category": "Furniture", "Sub-Category": "Chairs",
            "Product Name": "Chair B", "Sales": 150.0, "Quantity": 1,
            "Discount": 0.1, "Profit": 20.0, "Shipping Cost": 5.0,
            "Ship Mode": "Standard Class", "Order Priority": "Medium",
        },
        # Row 3: Negative sales → should be dropped
        {
            "Row ID": 3, "Order ID": "ORD-3", "Order Date": "2013-03-10",
            "Ship Date": "2013-03-12", "Customer ID": "C-3",
            "Customer Name": "Cara", "Segment": "Corporate",
            "Market": "EU", "Region": "Central", "Country": "France",
            "State": "Ile-de-France", "City": "Paris", "Postal Code": None,
            "Product ID": "P-2", "Category": "Furniture", "Sub-Category": "Chairs",
            "Product Name": "Chair B", "Sales": -100.0, "Quantity": 1,
            "Discount": 0.0, "Profit": -20.0, "Shipping Cost": 5.0,
            "Ship Mode": "Standard Class", "Order Priority": "Low",
        },
        # Row 4: Invalid date → should be dropped
        {
            "Row ID": 4, "Order ID": "ORD-4", "Order Date": "not-a-date",
            "Ship Date": "2013-04-05", "Customer ID": "C-4",
            "Customer Name": "Dan", "Segment": "Home Office",
            "Market": "APAC", "Region": "Oceania", "Country": "Australia",
            "State": "NSW", "City": "Sydney", "Postal Code": None,
            "Product ID": "P-3", "Category": "Office Supplies", "Sub-Category": "Paper",
            "Product Name": "Paper C", "Sales": 75.0, "Quantity": 3,
            "Discount": 0.0, "Profit": 15.0, "Shipping Cost": 4.0,
            "Ship Mode": "First Class", "Order Priority": "High",
        },
        # Row 5: Valid ISO YYYY-MM-DD
        {
            "Row ID": 5, "Order ID": "ORD-5", "Order Date": "2014-11-20",
            "Ship Date": "2014-11-22", "Customer ID": "C-5",
            "Customer Name": "Eva", "Segment": "Consumer",
            "Market": "APAC", "Region": "Oceania", "Country": "Australia",
            "State": "Victoria", "City": "Melbourne", "Postal Code": None,
            "Product ID": "P-4", "Category": "Technology", "Sub-Category": "Accessories",
            "Product Name": "Headset D", "Sales": 300.0, "Quantity": 3,
            "Discount": 0.0, "Profit": 90.0, "Shipping Cost": 12.0,
            "Ship Mode": "Same Day", "Order Priority": "Critical",
        },
        # Row 6: Zero quantity → should be dropped
        {
            "Row ID": 6, "Order ID": "ORD-6", "Order Date": "2014-06-01",
            "Ship Date": "2014-06-03", "Customer ID": "C-6",
            "Customer Name": "Frank", "Segment": "Consumer",
            "Market": "US", "Region": "West", "Country": "United States",
            "State": "California", "City": "Los Angeles", "Postal Code": "90001",
            "Product ID": "P-5", "Category": "Office Supplies", "Sub-Category": "Binders",
            "Product Name": "Binder E", "Sales": 50.0, "Quantity": 0,
            "Discount": 0.0, "Profit": 10.0, "Shipping Cost": 2.0,
            "Ship Mode": "Standard Class", "Order Priority": "Low",
        },
    ])


# ---------------------------------------------------------------------------
# TEST CLASS 1 – Dataset Loading
# ---------------------------------------------------------------------------

class TestDatasetLoading(unittest.TestCase):
    """Test area 1: Dataset loading robustness."""

    def test_read_csv_safely_with_valid_data(self):
        import tempfile, csv
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["a", "b"])
            writer.writerow([1, 2])
            fname = f.name
        from data_cleaning import read_csv_safely
        df = read_csv_safely(Path(fname))
        self.assertEqual(len(df), 1)
        self.assertIn("a", df.columns)
        Path(fname).unlink()

    def test_production_csv_loads(self):
        raw_path = BASE_DIR / "dataset" / "sales_data.csv"
        if not raw_path.exists():
            self.skipTest("Raw dataset not found.")
        df = pd.read_csv(raw_path, encoding="latin1")
        self.assertEqual(len(df), 51290)
        self.assertIn("Sales", df.columns)

    def test_cleaned_csv_loads(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        self.assertGreater(len(df), 0)
        self.assertIn("total amount", df.columns)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(df["date"]))

    def test_star_schema_csvs_load(self):
        star_dir = BASE_DIR / "dataset" / "star_schema"
        for name in ["dim_date", "dim_customer", "dim_product", "dim_geography", "fact_sales"]:
            path = star_dir / f"{name}.csv"
            if not path.exists():
                self.skipTest(f"{name}.csv not found.")
            df = pd.read_csv(path)
            self.assertGreater(len(df), 0, f"{name} should not be empty")


# ---------------------------------------------------------------------------
# TEST CLASS 2 – Missing Value Handling
# ---------------------------------------------------------------------------

class TestMissingValueHandling(unittest.TestCase):
    """Test area 2: Missing value detection and handling."""

    def test_null_customer_id_removed(self):
        raw = _make_sample_raw()
        cleaned, audit = clean_sales_dataframe(raw)
        # Row 2 has null Customer ID → must be excluded
        self.assertNotIn("ORD-2", cleaned["transaction id"].values)

    def test_postal_code_missing_acceptable(self):
        """Postal Code is legitimately missing for non-US rows; must NOT cause row removal."""
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        # Row 5 (ORD-5, Oceania, no postal code) should still be present
        self.assertIn("ORD-5", cleaned["transaction id"].values)

    def test_null_rows_counted_in_audit(self):
        raw = _make_sample_raw()
        _, audit = clean_sales_dataframe(raw)
        # Row 2 is dropped in null_or_unparseable step
        self.assertGreater(audit["null_or_unparseable_removed"] + audit["non_positive_removed"], 0)

    def test_no_nulls_in_required_columns_after_cleaning(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        required = ["date", "transaction id", "customer id", "product category",
                    "product name", "quantity", "total amount"]
        for col in required:
            null_count = cleaned[col].isna().sum()
            self.assertEqual(null_count, 0, f"Column '{col}' has {null_count} nulls after cleaning")


# ---------------------------------------------------------------------------
# TEST CLASS 3 – Duplicate Detection
# ---------------------------------------------------------------------------

class TestDuplicateDetection(unittest.TestCase):
    """Test area 3: Exact duplicate identification and removal."""

    def test_exact_duplicate_removed(self):
        raw = _make_sample_raw()
        cleaned, audit = clean_sales_dataframe(raw)
        self.assertEqual(audit["exact_duplicates_removed"], 1)

    def test_no_duplicates_in_cleaned_df(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        dup_count = cleaned.duplicated().sum()
        self.assertEqual(dup_count, 0, "Cleaned DataFrame must have zero exact duplicates")

    def test_production_dataset_no_duplicates(self):
        raw_path = BASE_DIR / "dataset" / "sales_data.csv"
        if not raw_path.exists():
            self.skipTest("Raw dataset not found.")
        df = pd.read_csv(raw_path, encoding="latin1")
        self.assertEqual(df.duplicated().sum(), 0)


# ---------------------------------------------------------------------------
# TEST CLASS 4 – Date Validation
# ---------------------------------------------------------------------------

class TestDateValidation(unittest.TestCase):
    """Test area 4: Date parsing and validation."""

    def test_invalid_date_row_removed(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        self.assertNotIn("ORD-4", cleaned["transaction id"].values)

    def test_dd_mm_yyyy_parsed_correctly(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        row = cleaned[cleaned["transaction id"] == "ORD-1"]
        self.assertFalse(row.empty)
        self.assertEqual(row.iloc[0]["date"].month, 7)
        self.assertEqual(row.iloc[0]["date"].day, 31)
        self.assertEqual(row.iloc[0]["date"].year, 2012)

    def test_yyyy_mm_dd_parsed_correctly(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        row = cleaned[cleaned["transaction id"] == "ORD-5"]
        self.assertFalse(row.empty)
        self.assertEqual(row.iloc[0]["date"].year, 2014)
        self.assertEqual(row.iloc[0]["date"].month, 11)
        self.assertEqual(row.iloc[0]["date"].day, 20)

    def test_production_dates_all_valid(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        invalid = df["date"].isna().sum()
        self.assertEqual(invalid, 0, f"{invalid} invalid dates found in cleaned data")

    def test_date_range_2011_to_2014(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        self.assertEqual(df["date"].dt.year.min(), 2011)
        self.assertEqual(df["date"].dt.year.max(), 2014)


# ---------------------------------------------------------------------------
# TEST CLASS 5 – Sales Calculations
# ---------------------------------------------------------------------------

class TestSalesCalculations(unittest.TestCase):
    """Test area 5: Total sales, average order value, profit margin."""

    def test_total_sales_on_sample(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        # Only ORD-1 (200) and ORD-5 (300) should survive
        self.assertAlmostEqual(float(cleaned["total amount"].sum()), 500.0, places=2)

    def test_production_total_sales(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path)
        total = round(float(df["total amount"].sum()), 2)
        self.assertAlmostEqual(total, 12642501.91, places=2)

    def test_no_negative_or_zero_sales(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        invalid = (cleaned["total amount"] <= 0).sum()
        self.assertEqual(invalid, 0)

    def test_negative_sales_removed(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        self.assertNotIn("ORD-3", cleaned["transaction id"].values)

    def test_kpis_total_revenue(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        kpis = compute_kpis(df)
        self.assertAlmostEqual(kpis["Total Revenue"], 12642501.91, places=2)


# ---------------------------------------------------------------------------
# TEST CLASS 6 – Order Calculations
# ---------------------------------------------------------------------------

class TestOrderCalculations(unittest.TestCase):
    """Test area 6: Order count, average order value, units sold."""

    def test_unique_orders_count(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path)
        kpis = compute_kpis(df)
        self.assertEqual(kpis["Total Orders"], 25035)

    def test_average_order_value_formula(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        kpis = compute_kpis(df)
        expected_aov = round(kpis["Total Revenue"] / kpis["Total Orders"], 2)
        self.assertAlmostEqual(kpis["Average Order Value"], expected_aov, places=2)

    def test_units_sold_positive(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        kpis = compute_kpis(df)
        self.assertGreater(kpis["Units Sold"], 0)

    def test_zero_quantity_rows_removed(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        # Row 6 (ORD-6) has quantity=0 → must be dropped
        self.assertNotIn("ORD-6", cleaned["transaction id"].values)
        invalid_qty = (cleaned["quantity"] <= 0).sum()
        self.assertEqual(invalid_qty, 0)


# ---------------------------------------------------------------------------
# TEST CLASS 7 – Top-10 Product Ranking
# ---------------------------------------------------------------------------

class TestTopProductRanking(unittest.TestCase):
    """Test area 7: Top-10 product ranking correctness."""

    def test_top_10_returns_exactly_10_rows(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        top10 = get_top_products(df, 10)
        self.assertEqual(len(top10), 10)

    def test_top_product_is_apple_smartphone(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        top10 = get_top_products(df, 10)
        self.assertEqual(top10.iloc[0]["product name"], "Apple Smart Phone, Full Size")

    def test_top_10_sorted_descending(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        top10 = get_top_products(df, 10)
        sales = top10["total amount"].tolist()
        self.assertEqual(sales, sorted(sales, reverse=True))

    def test_top_10_sql_vs_python_agreement(self):
        """Top product must be the same between Python and SQLite."""
        star_dir = BASE_DIR / "dataset" / "star_schema"
        if not (star_dir / "fact_sales.csv").exists():
            self.skipTest("Star schema CSVs not found.")
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        df = pd.read_csv(clean_path, parse_dates=["date"])
        py_top = get_top_products(df, 1)
        py_top_product = py_top.iloc[0]["product name"]

        fact = pd.read_csv(star_dir / "fact_sales.csv", keep_default_na=False)
        prod = pd.read_csv(star_dir / "dim_product.csv", keep_default_na=False)
        conn = sqlite3.connect(":memory:")
        fact.to_sql("fact_sales", conn, if_exists="replace", index=False)
        prod.to_sql("dim_product", conn, if_exists="replace", index=False)
        sql_top = pd.read_sql_query(
            "SELECT p.product_name, ROUND(SUM(f.sales_amount),2) AS ts "
            "FROM fact_sales f JOIN dim_product p ON f.product_key=p.product_key "
            "GROUP BY p.product_name ORDER BY ts DESC LIMIT 1",
            conn,
        )
        conn.close()
        self.assertEqual(py_top_product, sql_top.iloc[0]["product_name"])


# ---------------------------------------------------------------------------
# TEST CLASS 8 – Monthly Sales Aggregation
# ---------------------------------------------------------------------------

class TestMonthlySalesAggregation(unittest.TestCase):
    """Test area 8: Monthly sales trend correctness."""

    def test_monthly_trend_returns_48_months(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        monthly = get_monthly_trend(df)
        self.assertEqual(len(monthly), 48)

    def test_monthly_first_month_is_jan_2011(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        monthly = get_monthly_trend(df)
        self.assertEqual(monthly.iloc[0]["Month"], "2011-01")

    def test_monthly_last_month_is_dec_2014(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        monthly = get_monthly_trend(df)
        self.assertEqual(monthly.iloc[-1]["Month"], "2014-12")

    def test_monthly_sales_sum_equals_total(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        monthly = get_monthly_trend(df)
        total_from_monthly = round(float(monthly["Sales"].sum()), 2)
        total_direct = round(float(df["total amount"].sum()), 2)
        self.assertAlmostEqual(total_from_monthly, total_direct, places=0)


# ---------------------------------------------------------------------------
# TEST CLASS 9 – Regional Sales Aggregation
# ---------------------------------------------------------------------------

class TestRegionalSalesAggregation(unittest.TestCase):
    """Test area 9: Regional and market-level aggregation correctness."""

    def test_region_filter_applies_correctly(self):
        raw = _make_sample_raw()
        cleaned, _ = clean_sales_dataframe(raw)
        oceania = apply_dashboard_filters(cleaned, regions=["Oceania"])
        self.assertEqual(len(oceania), 1)
        self.assertAlmostEqual(float(oceania["total amount"].sum()), 300.0, places=2)

    def test_top_region_by_sales(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        top_region = df.groupby("region")["total amount"].sum().idxmax()
        self.assertEqual(top_region, "Central")

    def test_regional_sales_sum_equals_total(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path, parse_dates=["date"])
        region_sum = round(float(df.groupby("region")["total amount"].sum().sum()), 2)
        total = round(float(df["total amount"].sum()), 2)
        self.assertAlmostEqual(region_sum, total, places=0)

    def test_all_7_markets_present(self):
        clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        if not clean_path.exists():
            self.skipTest("Cleaned dataset not found.")
        df = pd.read_csv(clean_path)
        markets = set(df["market"].unique())
        expected = {"US", "APAC", "EU", "Africa", "EMEA", "LATAM", "Canada"}
        self.assertEqual(markets, expected)


# ---------------------------------------------------------------------------
# TEST CLASS 10 – Reconciliation Calculations
# ---------------------------------------------------------------------------

class TestReconciliationCalculations(unittest.TestCase):
    """Test area 10: Cross-layer reconciliation within tolerance."""

    @classmethod
    def setUpClass(cls):
        cls.raw_path   = BASE_DIR / "dataset" / "sales_data.csv"
        cls.clean_path = BASE_DIR / "dataset" / "cleaned_sales_data.csv"
        cls.fact_path  = BASE_DIR / "dataset" / "star_schema" / "fact_sales.csv"
        cls.prod_path  = BASE_DIR / "dataset" / "star_schema" / "dim_product.csv"
        cls.date_path  = BASE_DIR / "dataset" / "star_schema" / "dim_date.csv"
        for p in [cls.raw_path, cls.clean_path, cls.fact_path]:
            if not p.exists():
                raise unittest.SkipTest(f"Required file not found: {p}")
        cls.raw   = pd.read_csv(cls.raw_path, encoding="latin1")
        cls.clean = pd.read_csv(cls.clean_path, parse_dates=["date"])
        cls.fact  = pd.read_csv(cls.fact_path, keep_default_na=False)

    def test_row_counts_match_across_all_layers(self):
        self.assertEqual(len(self.raw),   51290)
        self.assertEqual(len(self.clean), 51290)
        self.assertEqual(len(self.fact),  51290)

    def test_sales_variance_within_01pct_cleaned_vs_raw(self):
        raw_total   = float(pd.to_numeric(self.raw["Sales"], errors="coerce").sum())
        clean_total = float(self.clean["total amount"].sum())
        diff_pct    = abs(raw_total - clean_total) / abs(raw_total) * 100
        self.assertLessEqual(diff_pct, 0.1,
                             f"Cleaned CSV variance {diff_pct:.4f}% exceeds 0.1%")

    def test_sales_variance_within_01pct_fact_vs_raw(self):
        raw_total  = float(pd.to_numeric(self.raw["Sales"], errors="coerce").sum())
        fact_total = float(self.fact["sales_amount"].sum())
        diff_pct   = abs(raw_total - fact_total) / abs(raw_total) * 100
        self.assertLessEqual(diff_pct, 0.1,
                             f"Fact CSV variance {diff_pct:.4f}% exceeds 0.1%")

    def test_sqlite_star_schema_sales_agree_with_csv(self):
        """Load star schema into SQLite; total must match raw CSV within 0.1%."""
        prod = pd.read_csv(self.prod_path, keep_default_na=False)
        conn = sqlite3.connect(":memory:")
        self.fact.to_sql("fact_sales", conn, if_exists="replace", index=False)
        prod.to_sql("dim_product",    conn, if_exists="replace", index=False)
        sql_total = float(
            pd.read_sql_query("SELECT ROUND(SUM(sales_amount),2) FROM fact_sales", conn)
            .iloc[0, 0]
        )
        conn.close()
        raw_total = float(pd.to_numeric(self.raw["Sales"], errors="coerce").sum())
        diff_pct  = abs(raw_total - sql_total) / abs(raw_total) * 100
        self.assertLessEqual(diff_pct, 0.1,
                             f"SQLite variance {diff_pct:.4f}% exceeds 0.1%")

    def test_kpis_match_expected_values(self):
        kpis = compute_kpis(self.clean)
        self.assertAlmostEqual(kpis["Total Revenue"], 12642501.91, places=2)
        self.assertEqual(kpis["Total Orders"], 25035)
        self.assertEqual(kpis["Unique Customers"], 1590)
        self.assertEqual(kpis["Units Sold"], 178312)

    def test_top_10_products_verified(self):
        top10 = get_top_products(self.clean, 10)
        self.assertEqual(len(top10), 10)
        self.assertEqual(top10.iloc[0]["product name"], "Apple Smart Phone, Full Size")

    def test_monthly_48_months_verified(self):
        monthly = get_monthly_trend(self.clean)
        self.assertEqual(len(monthly), 48)
        self.assertEqual(monthly.iloc[0]["Month"],  "2011-01")
        self.assertEqual(monthly.iloc[-1]["Month"], "2014-12")


# ---------------------------------------------------------------------------
# ORIGINAL TESTS (preserved from test_retail_pipeline.py original version)
# ---------------------------------------------------------------------------

class TestCleaningEdgeCases(unittest.TestCase):
    """Original edge-case tests for the cleaning pipeline."""

    def _sample_raw_df(self) -> pd.DataFrame:
        return _make_sample_raw()

    def test_cleaning_removes_dups_nulls_negatives_and_bad_dates(self):
        cleaned, audit = clean_sales_dataframe(self._sample_raw_df())
        self.assertEqual(audit["original_rows"], 7)
        self.assertEqual(audit["exact_duplicates_removed"], 1)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(set(cleaned["transaction id"]), {"ORD-1", "ORD-5"})
        self.assertAlmostEqual(float(cleaned["total amount"].sum()), 500.0)

    def test_star_schema_export_preserves_totals(self):
        cleaned, _ = clean_sales_dataframe(self._sample_raw_df())
        with tempfile.TemporaryDirectory() as tmp:
            counts = export_star_schema(cleaned, Path(tmp))
            self.assertEqual(counts["fact_sales"], 2)
            fact = pd.read_csv(Path(tmp) / "fact_sales.csv")
            self.assertAlmostEqual(float(fact["sales_amount"].sum()), 500.0)

    def test_region_slicer_and_kpis(self):
        cleaned, _ = clean_sales_dataframe(self._sample_raw_df())
        oceania = apply_dashboard_filters(cleaned, regions=["Oceania"])
        self.assertEqual(len(oceania), 1)
        kpis = compute_dashboard_kpis(oceania)
        self.assertAlmostEqual(kpis["total_sales"], 300.0)
        self.assertEqual(kpis["total_orders"], 1)
        self.assertEqual(kpis["units_sold"], 3)
        date_filtered = apply_dashboard_filters(
            cleaned, date_range=(date(2014, 1, 1), date(2014, 12, 31))
        )
        self.assertEqual(len(date_filtered), 1)
        self.assertEqual(date_filtered.iloc[0]["region"], "Oceania")


if __name__ == "__main__":
    unittest.main(verbosity=2)
