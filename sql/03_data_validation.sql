-- ============================================================================
-- Project 1: Retail Sales Performance Dashboard
-- Script: 03_data_validation.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Post-load data validation and quality checks on star schema tables
-- ============================================================================

-- ===== 1. ROW COUNT RECONCILIATION =====
-- Expected: 51,290 rows from raw Kaggle CSV
SELECT
    'FACT_SALES'       AS table_name,
    COUNT(*)           AS row_count,
    51290              AS expected_rows,
    CASE WHEN COUNT(*) = 51290 THEN 'PASS' ELSE 'FAIL' END AS status
FROM fact_sales
UNION ALL
SELECT 'DIM_DATE',      COUNT(*), NULL, 'INFO' FROM dim_date
UNION ALL
SELECT 'DIM_CUSTOMER',  COUNT(*), NULL, 'INFO' FROM dim_customer
UNION ALL
SELECT 'DIM_PRODUCT',   COUNT(*), NULL, 'INFO' FROM dim_product
UNION ALL
SELECT 'DIM_GEOGRAPHY', COUNT(*), NULL, 'INFO' FROM dim_geography;

-- ===== 2. TOTAL SALES ACCURACY =====
-- Source CSV total: $12,642,501.91
-- Tolerance: within 0.1%
SELECT
    ROUND(SUM(sales_amount), 2)                        AS sql_total_sales,
    12642501.91                                        AS expected_sales,
    ROUND(ABS(SUM(sales_amount) - 12642501.91)
          / 12642501.91 * 100, 4)                     AS variance_pct,
    CASE
        WHEN ROUND(ABS(SUM(sales_amount) - 12642501.91)
             / 12642501.91 * 100, 4) <= 0.1
        THEN 'PASS'
        ELSE 'FAIL'
    END                                                AS status
FROM fact_sales;

-- ===== 3. REFERENTIAL INTEGRITY: ORPHAN CHECKS =====
-- All fact_sales rows must resolve to valid dimension keys
SELECT 'Orphan order_date_key' AS check_name, COUNT(*) AS orphan_count
FROM fact_sales f
WHERE NOT EXISTS (SELECT 1 FROM dim_date d WHERE d.date_key = f.order_date_key)
UNION ALL
SELECT 'Orphan ship_date_key', COUNT(*)
FROM fact_sales f
WHERE NOT EXISTS (SELECT 1 FROM dim_date d WHERE d.date_key = f.ship_date_key)
UNION ALL
SELECT 'Orphan customer_id', COUNT(*)
FROM fact_sales f
WHERE NOT EXISTS (SELECT 1 FROM dim_customer c WHERE c.customer_id = f.customer_id)
UNION ALL
SELECT 'Orphan product_key', COUNT(*)
FROM fact_sales f
WHERE NOT EXISTS (SELECT 1 FROM dim_product p WHERE p.product_key = f.product_key)
UNION ALL
SELECT 'Orphan geography_key', COUNT(*)
FROM fact_sales f
WHERE NOT EXISTS (SELECT 1 FROM dim_geography g WHERE g.geography_key = f.geography_key);

-- ===== 4. BUSINESS RULE: NO NEGATIVE/ZERO SALES =====
SELECT
    SUM(CASE WHEN sales_amount <= 0 THEN 1 ELSE 0 END) AS non_positive_sales,
    SUM(CASE WHEN quantity      <= 0 THEN 1 ELSE 0 END) AS non_positive_qty,
    SUM(CASE WHEN unit_price    <= 0 THEN 1 ELSE 0 END) AS non_positive_unit_price
FROM fact_sales;

-- ===== 5. DATE VALIDITY CHECKS =====
SELECT
    SUM(CASE WHEN order_date_key < 20110101 OR order_date_key > 20141231 THEN 1 ELSE 0 END) AS out_of_range_order_dates,
    SUM(CASE WHEN ship_date_key  < order_date_key                        THEN 1 ELSE 0 END) AS ship_before_order,
    SUM(CASE WHEN shipping_days  < 0                                     THEN 1 ELSE 0 END) AS negative_ship_days
FROM fact_sales;

-- ===== 6. UNIQUENESS CHECKS =====
-- Duplicate primary keys
SELECT 'Duplicate row_id in fact_sales' AS check_name,
       COUNT(*) - COUNT(DISTINCT row_id) AS duplicate_count
FROM fact_sales
UNION ALL
SELECT 'Duplicate date_key in dim_date',
       COUNT(*) - COUNT(DISTINCT date_key)
FROM dim_date
UNION ALL
SELECT 'Duplicate customer_id in dim_customer',
       COUNT(*) - COUNT(DISTINCT customer_id)
FROM dim_customer
UNION ALL
SELECT 'Duplicate product_key in dim_product',
       COUNT(*) - COUNT(DISTINCT product_key)
FROM dim_product
UNION ALL
SELECT 'Duplicate geography_key in dim_geography',
       COUNT(*) - COUNT(DISTINCT geography_key)
FROM dim_geography;

-- ===== 7. NULL CHECKS ON MANDATORY COLUMNS =====
SELECT
    SUM(CASE WHEN order_id      IS NULL THEN 1 ELSE 0 END) AS null_order_id,
    SUM(CASE WHEN customer_id   IS NULL THEN 1 ELSE 0 END) AS null_customer_id,
    SUM(CASE WHEN product_key   IS NULL THEN 1 ELSE 0 END) AS null_product_key,
    SUM(CASE WHEN sales_amount  IS NULL THEN 1 ELSE 0 END) AS null_sales_amount,
    SUM(CASE WHEN quantity       IS NULL THEN 1 ELSE 0 END) AS null_quantity
FROM fact_sales;

-- ===== 8. DISCOUNT RANGE CHECK =====
-- Discount must be between 0 and 1 (percentage expressed as fraction)
SELECT
    COUNT(*)                                              AS total_rows,
    SUM(CASE WHEN discount < 0 OR discount > 1 THEN 1 ELSE 0 END) AS invalid_discounts,
    MIN(discount)                                         AS min_discount,
    MAX(discount)                                         AS max_discount
FROM fact_sales;

-- ===== 9. PRODUCT CATEGORY DISTRIBUTION =====
SELECT
    p.category,
    COUNT(DISTINCT p.product_key)   AS unique_products,
    COUNT(DISTINCT f.order_id)      AS total_orders,
    SUM(f.quantity)                 AS units_sold,
    ROUND(SUM(f.sales_amount), 2)   AS total_sales
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY total_sales DESC;

-- ===== 10. MARKET COVERAGE CHECK =====
SELECT
    g.market,
    g.region,
    COUNT(DISTINCT f.order_id)      AS orders,
    ROUND(SUM(f.sales_amount), 2)   AS total_sales
FROM fact_sales f
JOIN dim_geography g ON f.geography_key = g.geography_key
GROUP BY g.market, g.region
ORDER BY g.market, total_sales DESC;
