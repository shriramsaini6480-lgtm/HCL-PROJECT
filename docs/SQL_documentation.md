# Oracle SQL Implementation & Schema Documentation

## Database Specifications
- **Target RDBMS:** Oracle Database 19c / 21c / 23ai
- **Local Testing Engine:** SQLite 3 (ANSI SQL-92 / OLAP compliant)
- **Data Model:** Kimball Star Schema (4 Dimensions + 1 Fact Table)
- **Grain:** 1 record in `fact_sales` = 1 distinct order line item (`row_id`)

---

## 1. Schema Architecture & Data Types

### 1.1 `dim_date`
Provides rich temporal hierarchies to support time intelligence calculations.
| Column | Oracle Data Type | Constraints / Description |
|---|---|---|
| `date_key` | `NUMBER(8)` | PRIMARY KEY (YYYYMMDD integer) |
| `full_date` | `DATE` | NOT NULL (Calendar date) |
| `year` | `NUMBER(4)` | NOT NULL (2011 - 2014) |
| `quarter` | `NUMBER(1)` | NOT NULL (1 to 4) |
| `quarter_label` | `VARCHAR2(10)` | NOT NULL (e.g., 'Q1 2011') |
| `month_num` | `NUMBER(2)` | NOT NULL (1 to 12) |
| `month_name` | `VARCHAR2(10)` | NOT NULL ('Jan', 'Feb', etc.) |
| `year_month` | `VARCHAR2(7)` | NOT NULL ('YYYY-MM') |
| `day_of_month` | `NUMBER(2)` | NOT NULL (1 to 31) |
| `day_name` | `VARCHAR2(15)` | NOT NULL ('Monday', etc.) |
| `is_weekend` | `NUMBER(1)` | NOT NULL (1 = Weekend, 0 = Weekday) |

### 1.2 `dim_customer`
Stores customer demographics and market segmentations.
| Column | Oracle Data Type | Constraints / Description |
|---|---|---|
| `customer_id` | `VARCHAR2(30)` | PRIMARY KEY |
| `customer_name` | `VARCHAR2(120)`| NOT NULL |
| `segment` | `VARCHAR2(40)` | NOT NULL ('Consumer', 'Corporate', 'Home Office') |

### 1.3 `dim_product`
Stores catalog details. Uses a surrogate key to accommodate identical `product_id` values mapped to varied localized product naming.
| Column | Oracle Data Type | Constraints / Description |
|---|---|---|
| `product_key` | `NUMBER(10)` | PRIMARY KEY (Surrogate integer) |
| `product_id` | `VARCHAR2(40)` | NOT NULL |
| `product_name` | `VARCHAR2(255)`| NOT NULL |
| `category` | `VARCHAR2(50)` | NOT NULL ('Technology', 'Furniture', 'Office Supplies') |
| `sub_category` | `VARCHAR2(50)` | NOT NULL (17 distinct sub-categories) |

### 1.4 `dim_geography`
Stores worldwide hierarchical geographic entities.
| Column | Oracle Data Type | Constraints / Description |
|---|---|---|
| `geography_key`| `NUMBER(10)` | PRIMARY KEY (Surrogate integer) |
| `market` | `VARCHAR2(30)` | NOT NULL (7 markets: US, EU, APAC, etc.) |
| `region` | `VARCHAR2(40)` | NOT NULL (13 regions: Central, South, etc.) |
| `country` | `VARCHAR2(100)`| NOT NULL (147 distinct countries) |
| `state` | `VARCHAR2(100)`| NOT NULL |
| `city` | `VARCHAR2(100)`| NOT NULL |
| `postal_code` | `VARCHAR2(20)` | NULLABLE (Present for US, null for non-US) |

### 1.5 `fact_sales`
Central transactional fact table storing order financial metrics and dimensional foreign keys.
| Column | Oracle Data Type | Constraints / Description |
|---|---|---|
| `row_id` | `NUMBER(10)` | PRIMARY KEY |
| `order_id` | `VARCHAR2(30)` | NOT NULL (Business Order Identifier) |
| `order_date_key` | `NUMBER(8)` | NOT NULL, FK → `dim_date(date_key)` |
| `ship_date_key` | `NUMBER(8)` | NOT NULL, FK → `dim_date(date_key)` |
| `customer_id` | `VARCHAR2(30)` | NOT NULL, FK → `dim_customer(customer_id)` |
| `product_key` | `NUMBER(10)` | NOT NULL, FK → `dim_product(product_key)` |
| `geography_key` | `NUMBER(10)` | NOT NULL, FK → `dim_geography(geography_key)` |
| `ship_mode` | `VARCHAR2(30)` | NOT NULL ('Standard Class', 'Second Class', etc.) |
| `order_priority`| `VARCHAR2(30)` | NOT NULL ('Critical', 'High', 'Medium', 'Low') |
| `quantity` | `NUMBER(10)` | NOT NULL, `CHECK (quantity > 0)` |
| `unit_price` | `NUMBER(14, 4)`| NOT NULL (Sales Amount / Quantity) |
| `discount` | `NUMBER(8, 4)` | NOT NULL, DEFAULT 0 |
| `sales_amount` | `NUMBER(14, 4)`| NOT NULL, `CHECK (sales_amount > 0)` |
| `profit` | `NUMBER(14, 4)`| NOT NULL, DEFAULT 0 |
| `shipping_cost` | `NUMBER(14, 4)`| NOT NULL, DEFAULT 0 |
| `shipping_days` | `NUMBER(5)` | NOT NULL, DEFAULT 0 |

---

## 2. SQL Scripts Catalog

| Script File | Purpose & Contents |
|---|---|
| `01_create_tables.sql` (`01_ddl_star_schema.sql`) | Idempotent drop blocks, table DDLs, check constraints, foreign keys, and analytical B-Tree indexes. |
| `02_load_data.sql` | Oracle `MERGE` and `INSERT INTO ... SELECT` statements populating dimensions and fact table from flat staging. |
| `03_data_validation.sql` | 10 automated Oracle validation queries checking row counts, total sales tolerance, foreign key orphans, date ranges, and duplicates. |
| `04_sales_analysis.sql` | Analytical queries: 7 Core KPIs, category performance, regional sales, Top 10 products, Bottom 10 products, monthly trends, customer segments, and YoY growth. |
| `05_window_functions.sql` | Advanced analytical queries utilizing `RANK`, `DENSE_RANK`, `LAG`, `LEAD`, `SUM() OVER`, `AVG() OVER (MOVING)`, `NTILE(4)`, `PERCENT_RANK`, `FIRST_VALUE`, and `LAST_VALUE`. |
| `06_create_views.sql` | 8 enterprise reporting views including `vw_sales_kpi_summary`, `vw_monthly_sales_trend`, `vw_top_10_products`, `vw_bottom_10_products`, `vw_regional_sales`, `vw_category_performance`, `vw_customer_performance`, and denormalized `vw_powerbi_sales_model`. |

---

## 3. Database Execution Instructions
1. Run `sql/01_create_tables.sql` in Oracle SQL Developer / SQL*Plus.
2. Load staging data via `sql/fact_sales.ctl` or execute `python sql/load_and_verify.py --mode oracle`.
3. Execute `sql/02_load_data.sql` to populate dimensions and fact table.
4. Execute `sql/03_data_validation.sql` to confirm zero data quality issues.
5. Execute `sql/04_sales_analysis.sql` and `sql/05_window_functions.sql` to output business analysis.
6. Execute `sql/06_create_views.sql` to create reusable views for reporting.
