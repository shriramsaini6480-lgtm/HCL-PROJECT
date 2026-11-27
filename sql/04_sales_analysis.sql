-- ============================================================================
-- Project 1: Retail Sales Performance Dashboard
-- Script: 04_sales_analysis.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Business KPIs, JOINs, GROUP BY, CASE statements, aggregate functions
-- ============================================================================
-- NOTE: This file replaces the previously named 03_analytical_queries.sql.
-- The original analytical queries content is preserved and extended here.
-- ============================================================================

-- ===== 1. EXECUTIVE KPI SUMMARY (7 KPIs) =====
SELECT
    COUNT(*)                                                        AS line_items,
    COUNT(DISTINCT f.order_id)                                      AS total_orders,
    COUNT(DISTINCT f.customer_id)                                   AS unique_customers,
    SUM(f.quantity)                                                 AS total_units_sold,
    ROUND(SUM(f.sales_amount), 2)                                   AS total_sales,
    ROUND(SUM(f.profit), 2)                                         AS total_profit,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2)
                                                                    AS avg_order_value,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales_amount), 0)) * 100, 2)
                                                                    AS profit_margin_pct,
    ROUND(SUM(f.shipping_cost), 2)                                  AS total_shipping_cost,
    ROUND(AVG(f.discount) * 100, 2)                                 AS avg_discount_pct
FROM fact_sales f;

-- ===== 2. SALES BY CATEGORY (GROUP BY + CASE for segment labelling) =====
SELECT
    p.category,
    COUNT(DISTINCT f.order_id)      AS total_orders,
    SUM(f.quantity)                 AS units_sold,
    ROUND(SUM(f.sales_amount), 2)   AS total_sales,
    ROUND(SUM(f.profit), 2)         AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales_amount), 0)) * 100, 2)
                                    AS profit_margin_pct,
    ROUND(SUM(f.sales_amount) / NULLIF(SUM(SUM(f.sales_amount)) OVER (), 0) * 100, 2)
                                    AS pct_of_total_sales,
    CASE
        WHEN ROUND((SUM(f.profit) / NULLIF(SUM(f.sales_amount), 0)) * 100, 2) >= 15
        THEN 'High Margin'
        WHEN ROUND((SUM(f.profit) / NULLIF(SUM(f.sales_amount), 0)) * 100, 2) >= 10
        THEN 'Medium Margin'
        ELSE 'Low Margin'
    END                             AS margin_tier
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY total_sales DESC;

-- ===== 3. SALES BY REGION (GROUP BY + aggregate + CASE for region tier) =====
SELECT
    g.market,
    g.region,
    COUNT(DISTINCT f.order_id)      AS total_orders,
    COUNT(DISTINCT f.customer_id)   AS unique_customers,
    SUM(f.quantity)                 AS units_sold,
    ROUND(SUM(f.sales_amount), 2)   AS total_sales,
    ROUND(SUM(f.profit), 2)         AS total_profit,
    ROUND((SUM(f.profit) / NULLIF(SUM(f.sales_amount), 0)) * 100, 2)
                                    AS profit_margin_pct,
    CASE
        WHEN SUM(f.sales_amount) >= 1000000 THEN 'Tier 1 (>=$1M)'
        WHEN SUM(f.sales_amount) >=  500000 THEN 'Tier 2 (>=$500K)'
        ELSE 'Tier 3 (<$500K)'
    END                             AS region_tier
FROM fact_sales f
JOIN dim_geography g ON f.geography_key = g.geography_key
GROUP BY g.market, g.region
ORDER BY total_sales DESC;

-- ===== 4. TOP 10 PRODUCTS (JOIN + GROUP BY + RANK + DENSE_RANK) =====
WITH product_perf AS (
    SELECT
        p.category,
        p.sub_category,
        p.product_name,
        COUNT(DISTINCT f.order_id)      AS orders_count,
        SUM(f.quantity)                 AS units_sold,
        ROUND(SUM(f.sales_amount), 2)   AS total_sales,
        ROUND(SUM(f.profit), 2)         AS total_profit
    FROM fact_sales f
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.category, p.sub_category, p.product_name
)
SELECT
    RANK()       OVER (ORDER BY total_sales DESC)       AS sales_rank,
    DENSE_RANK() OVER (ORDER BY total_sales DESC)       AS dense_sales_rank,
    category,
    sub_category,
    product_name,
    orders_count,
    units_sold,
    total_sales,
    total_profit,
    ROUND(total_sales / SUM(total_sales) OVER () * 100, 2) AS pct_of_total_sales
FROM product_perf
WHERE RANK() OVER (ORDER BY total_sales DESC) <= 10
ORDER BY sales_rank;

-- ===== 5. LOWEST-PERFORMING 10 PRODUCTS =====
WITH product_sales AS (
    SELECT
        p.category,
        p.product_name,
        COUNT(DISTINCT f.order_id)      AS orders_count,
        SUM(f.quantity)                 AS units_sold,
        ROUND(SUM(f.sales_amount), 2)   AS total_sales,
        ROUND(SUM(f.profit), 2)         AS total_profit
    FROM fact_sales f
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.category, p.product_name
)
SELECT *
FROM (
    SELECT
        RANK() OVER (ORDER BY total_sales ASC) AS bottom_rank,
        category, product_name, orders_count, units_sold, total_sales, total_profit
    FROM product_sales
)
WHERE bottom_rank <= 10
ORDER BY bottom_rank;

-- ===== 6. MONTHLY SALES TREND =====
SELECT
    d.year_month,
    d.year,
    d.month_num,
    COUNT(DISTINCT f.order_id)      AS total_orders,
    SUM(f.quantity)                 AS units_sold,
    ROUND(SUM(f.sales_amount), 2)   AS monthly_sales,
    ROUND(SUM(f.profit), 2)         AS monthly_profit
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.year_month, d.year, d.month_num
ORDER BY d.year, d.month_num;

-- ===== 7. CUSTOMER SEGMENT ANALYSIS =====
SELECT
    c.segment,
    COUNT(DISTINCT f.customer_id)   AS unique_customers,
    COUNT(DISTINCT f.order_id)      AS total_orders,
    SUM(f.quantity)                 AS units_purchased,
    ROUND(SUM(f.sales_amount), 2)   AS total_sales,
    ROUND(SUM(f.profit), 2)         AS total_profit,
    ROUND(SUM(f.sales_amount) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2)
                                    AS avg_order_value
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.segment
ORDER BY total_sales DESC;

-- ===== 8. TOP 10 CUSTOMERS =====
SELECT *
FROM (
    SELECT
        RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) AS customer_rank,
        c.customer_id,
        c.customer_name,
        c.segment,
        COUNT(DISTINCT f.order_id)      AS order_count,
        SUM(f.quantity)                 AS units_purchased,
        ROUND(SUM(f.sales_amount), 2)   AS total_sales,
        ROUND(SUM(f.profit), 2)         AS total_profit
    FROM fact_sales f
    JOIN dim_customer c ON f.customer_id = c.customer_id
    GROUP BY c.customer_id, c.customer_name, c.segment
)
WHERE customer_rank <= 10
ORDER BY customer_rank;

-- ===== 9. SHIP MODE ANALYSIS =====
SELECT
    f.ship_mode,
    COUNT(DISTINCT f.order_id)              AS total_orders,
    ROUND(AVG(f.shipping_days), 1)          AS avg_shipping_days,
    ROUND(SUM(f.shipping_cost), 2)          AS total_shipping_cost,
    ROUND(AVG(f.shipping_cost), 2)          AS avg_shipping_cost_per_order,
    ROUND(SUM(f.sales_amount), 2)           AS total_sales,
    ROUND(SUM(f.sales_amount) / NULLIF(SUM(SUM(f.sales_amount)) OVER (), 0) * 100, 2)
                                            AS pct_of_total_sales
FROM fact_sales f
GROUP BY f.ship_mode
ORDER BY total_sales DESC;

-- ===== 10. YEAR-OVER-YEAR ANALYSIS BY CATEGORY =====
WITH yearly_cat AS (
    SELECT
        d.year,
        p.category,
        ROUND(SUM(f.sales_amount), 2)   AS annual_sales,
        ROUND(SUM(f.profit), 2)         AS annual_profit,
        COUNT(DISTINCT f.order_id)      AS annual_orders
    FROM fact_sales f
    JOIN dim_date d    ON f.order_date_key = d.date_key
    JOIN dim_product p ON f.product_key    = p.product_key
    GROUP BY d.year, p.category
)
SELECT
    year,
    category,
    annual_sales,
    annual_profit,
    annual_orders,
    LAG(annual_sales) OVER (PARTITION BY category ORDER BY year) AS prev_year_sales,
    ROUND(
        (annual_sales - LAG(annual_sales) OVER (PARTITION BY category ORDER BY year))
        / NULLIF(LAG(annual_sales) OVER (PARTITION BY category ORDER BY year), 0) * 100,
        2
    ) AS yoy_sales_growth_pct
FROM yearly_cat
ORDER BY category, year;
