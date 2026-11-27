# Retail Sales Performance Dashboard – Project Architecture

## System Overview

```mermaid
flowchart TD
    A["Raw CSV\nsales_data.csv\n51,290 rows\n$12,642,501.91"] --> B["data_cleaning.py\nEncoding detection\nDate parsing\nNull / dup / negative removal\nDerived features"]
    B --> C["cleaned_sales_data.csv\n51,290 rows\n0.0000% variance"]
    C --> D["Star Schema CSVs\ndataset/star_schema/"]
    D --> E["dim_date.csv\n1,468 rows"]
    D --> F["dim_customer.csv\n1,590 rows"]
    D --> G["dim_product.csv\n10,768 rows"]
    D --> H["dim_geography.csv\n3,847 rows"]
    D --> I["fact_sales.csv\n51,290 rows"]
    C --> J["analysis.py\nKPI computation\nAggregations"]
    C --> K["visualizations.py\nMatplotlib charts"]
    C --> L["python/exploratory_analysis.py\nEDA + outlier detection"]
    C --> M["python/sales_analysis.py\nExtended KPIs\nYoY / Sub-category"]
    C --> N["python/validation.py\nCross-layer reconciliation"]
    I --> O["sql/load_and_verify.py\nSQLite star schema\nSQL reconciliation"]
    J --> P["outputs/\nCSV summaries\ncharts/\nreports/"]
    P --> Q["app.py\nStreamlit Dashboard\nInteractive slicers\nPlotly charts"]
    I --> R["Oracle SQL\n01_ddl_star_schema.sql\n02_load_data.sql\n03_data_validation.sql\n04_sales_analysis.sql\n05_window_functions.sql\n06_create_views.sql"]
    R --> S["Power BI\npowerbi/measures.dax\npowerbi/POWERBI_DASHBOARD_GUIDE.md\npowerbi/Retail_Sales_Performance.pbix"]
```

## Layer Descriptions

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Raw Data | CSV (UTF-8 / Latin-1) | Original source truth |
| Cleaning | Python / Pandas | Standardize, validate, enrich |
| Star Schema | Python / CSV | Dimensional model for OLAP |
| Analysis | Python / NumPy | KPI and aggregation calculations |
| Visualisation | Matplotlib | Static chart generation |
| Interactive Dashboard | Streamlit / Plotly | Live drill-down with slicers |
| Relational DB | Oracle SQL / SQLite | SQL analytics and reporting views |
| BI Tool | Power BI | Executive self-service analytics |
| Testing | Python unittest | 10-class automated validation |

## Data Flow (Grain)

One row in `fact_sales` = **one order line item** (a single product within a single order).

Multiple line items can share the same `order_id` (multi-product orders).  
`total_orders` is always computed as `COUNT(DISTINCT order_id)`.

## Star Schema Entity Relationships

```
fact_sales ─── order_date_key ──► dim_date (PK: date_key)
           ─── ship_date_key  ──► dim_date
           ─── customer_id    ──► dim_customer (PK: customer_id)
           ─── product_key    ──► dim_product (PK: product_key)
           ─── geography_key  ──► dim_geography (PK: geography_key)
```
