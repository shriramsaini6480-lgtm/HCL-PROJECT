-- ============================================================================
-- Project 1: Retail Sales Performance Dashboard
-- Script: 05_window_functions.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Advanced Oracle Window Functions – RANK, DENSE_RANK, LAG, LEAD,
--          SUM OVER, AVG OVER, NTILE, PERCENT_RANK, FIRST_VALUE, LAST_VALUE
-- ============================================================================

-- ===== 1. MONTHLY SALES TREND WITH RUNNING TOTAL & MOM GROWTH (LAG + SUM OVER) =====
WITH monthly_agg AS (
    SELECT
        d.year,
        d.month_num,
        d.year_month,
        COUNT(DISTINCT f.order_id)      AS total_orders,
        SUM(f.quantity)                 AS units_sold,
        ROUND(SUM(f.sales_amount), 2)   AS monthly_sales,
        ROUND(SUM(f.profit), 2)         AS monthly_profit
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.month_num, d.year_month
)
SELECT
    year_month,
    total_orders,
    units_sold,
    monthly_sales,
    monthly_profit,
    -- Running total of sales
    ROUND(SUM(monthly_sales) OVER (ORDER BY year, month_num
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2)   AS running_total_sales,
    -- Month-over-month growth %
    ROUND(
        (monthly_sales - LAG(monthly_sales) OVER (ORDER BY year, month_num))
        / NULLIF(LAG(monthly_sales) OVER (ORDER BY year, month_num), 0) * 100,
        2
    )                                                             AS mom_growth_pct,
    -- Leading month sales (forecast context)
    LEAD(monthly_sales) OVER (ORDER BY year, month_num)           AS next_month_sales,
    -- 3-month moving average
    ROUND(AVG(monthly_sales) OVER (ORDER BY year, month_num
          ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2)           AS moving_avg_3m
FROM monthly_agg
ORDER BY year, month_num;

-- ===== 2. PRODUCT RANKING: RANK, DENSE_RANK, NTILE, PERCENT_RANK =====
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
    -- Global ranking
    RANK()         OVER (ORDER BY total_sales DESC)              AS global_rank,
    DENSE_RANK()   OVER (ORDER BY total_sales DESC)              AS dense_rank,
    -- Category-level ranking
    RANK()         OVER (PARTITION BY category ORDER BY total_sales DESC)
                                                                 AS category_rank,
    -- Performance quartile (1 = top 25%, 4 = bottom 25%)
    NTILE(4)       OVER (ORDER BY total_sales DESC)              AS sales_quartile,
    -- Relative rank (0.0 = top, 1.0 = bottom)
    ROUND(PERCENT_RANK() OVER (ORDER BY total_sales ASC), 4)    AS percent_rank_asc,
    category,
    sub_category,
    product_name,
    orders_count,
    units_sold,
    total_sales,
    total_profit,
    -- Cumulative distribution of sales
    ROUND(SUM(total_sales) OVER (ORDER BY total_sales DESC
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
          / SUM(total_sales) OVER () * 100, 2)                   AS cumulative_sales_pct
FROM product_perf
ORDER BY global_rank;

-- ===== 3. REGIONAL PERFORMANCE: PARTITION BY MARKET + RANK IN MARKET =====
WITH region_agg AS (
    SELECT
        g.market,
        g.region,
        COUNT(DISTINCT f.order_id)      AS total_orders,
        COUNT(DISTINCT f.customer_id)   AS unique_customers,
        ROUND(SUM(f.sales_amount), 2)   AS total_sales,
        ROUND(SUM(f.profit), 2)         AS total_profit
    FROM fact_sales f
    JOIN dim_geography g ON f.geography_key = g.geography_key
    GROUP BY g.market, g.region
)
SELECT
    market,
    region,
    total_orders,
    unique_customers,
    total_sales,
    total_profit,
    ROUND((total_profit / NULLIF(total_sales, 0)) * 100, 2)       AS profit_margin_pct,
    -- Rank within market
    RANK()         OVER (PARTITION BY market ORDER BY total_sales DESC)
                                                                   AS rank_in_market,
    DENSE_RANK()   OVER (PARTITION BY market ORDER BY total_sales DESC)
                                                                   AS dense_rank_in_market,
    -- Share of global sales
    ROUND(total_sales / SUM(total_sales) OVER () * 100, 2)        AS global_sales_share_pct,
    -- Share within market
    ROUND(total_sales / SUM(total_sales) OVER (PARTITION BY market) * 100, 2)
                                                                   AS market_sales_share_pct,
    -- Cumulative sales within market (ordered descending)
    ROUND(SUM(total_sales) OVER (PARTITION BY market ORDER BY total_sales DESC
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2)    AS market_cumulative_sales
FROM region_agg
ORDER BY market, rank_in_market;

-- ===== 4. CUSTOMER LIFETIME VALUE (CLV) RANKING & COHORT FIRST/LAST ORDER =====
WITH customer_agg AS (
    SELECT
        f.customer_id,
        c.customer_name,
        c.segment,
        COUNT(DISTINCT f.order_id)      AS total_orders,
        SUM(f.quantity)                 AS units_bought,
        ROUND(SUM(f.sales_amount), 2)   AS total_sales,
        ROUND(SUM(f.profit), 2)         AS total_profit,
        MIN(od.full_date)               AS first_order_date,
        MAX(od.full_date)               AS last_order_date
    FROM fact_sales f
    JOIN dim_customer c ON f.customer_id = c.customer_id
    JOIN dim_date od    ON f.order_date_key = od.date_key
    GROUP BY f.customer_id, c.customer_name, c.segment
)
SELECT
    RANK()         OVER (ORDER BY total_sales DESC)               AS clv_rank,
    NTILE(5)       OVER (ORDER BY total_sales DESC)               AS clv_quintile,
    customer_id,
    customer_name,
    segment,
    total_orders,
    units_bought,
    total_sales,
    total_profit,
    first_order_date,
    last_order_date,
    -- Days between first and last order (loyalty window)
    (last_order_date - first_order_date)                          AS loyalty_days,
    -- Global first / last customer (FIRST_VALUE / LAST_VALUE)
    FIRST_VALUE(customer_name) OVER (ORDER BY total_sales DESC
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS top_customer,
    LAST_VALUE (customer_name) OVER (ORDER BY total_sales DESC
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS bottom_customer
FROM customer_agg
ORDER BY clv_rank;

-- ===== 5. QUARTERLY TREND WITH YEAR-OVER-YEAR (LAG across 4 quarters) =====
WITH quarterly_agg AS (
    SELECT
        d.year,
        d.quarter,
        d.quarter_label,
        COUNT(DISTINCT f.order_id)      AS total_orders,
        SUM(f.quantity)                 AS units_sold,
        ROUND(SUM(f.sales_amount), 2)   AS quarterly_sales,
        ROUND(SUM(f.profit), 2)         AS quarterly_profit
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.quarter, d.quarter_label
)
SELECT
    quarter_label,
    year,
    quarter,
    total_orders,
    units_sold,
    quarterly_sales,
    quarterly_profit,
    -- Running total within year
    ROUND(SUM(quarterly_sales) OVER (PARTITION BY year ORDER BY quarter
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2)  AS ytd_sales,
    -- Same quarter prior year
    LAG(quarterly_sales, 4) OVER (ORDER BY year, quarter)        AS same_q_prev_year,
    -- YoY growth for the same quarter
    ROUND(
        (quarterly_sales - LAG(quarterly_sales, 4) OVER (ORDER BY year, quarter))
        / NULLIF(LAG(quarterly_sales, 4) OVER (ORDER BY year, quarter), 0) * 100,
        2
    )                                                             AS qoq_yoy_growth_pct
FROM quarterly_agg
ORDER BY year, quarter;
