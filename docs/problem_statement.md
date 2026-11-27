# Problem Statement & Business Objectives

## Executive Overview
**Project Name:** Retail Sales Performance Dashboard  
**Domain:** Retail and E-Commerce  
**Scope:** Global retail operations spanning 7 major world markets (US, EU, APAC, Africa, EMEA, LATAM, Canada), across 3 primary product categories (Technology, Furniture, Office Supplies).

---

## 1. Business Problem
In multi-national retail operations, executive management frequently faces information fragmentation across dispersed regional markets, disjointed product categories, and inconsistent transactional records. Without a consolidated analytics framework, leadership encounters several operational challenges:

1. **Unidentified Margin Erosion:** High-revenue products may mask underlying profitability deficits due to heavy discounting or excessive logistics and shipping expenses.
2. **Regional Inequities:** Disproportionate resource allocation occurring without normalized insight into market penetration, regional order volume, and contribution margin.
3. **Inventory Misalignment:** Unanticipated month-over-month swings and severe Q4 seasonality leading to inventory stockouts or costly surplus holding.
4. **Disjointed Cross-Departmental Reporting:** Discrepancies between finance, operations, and sales reporting stemming from ad-hoc filtering rules, unstandardized date parsers, and conflicting order deduplication.

---

## 2. Project Objectives

1. **Data Pipeline Standardization:** Implement an automated, idempotent data cleaning and validation pipeline in Python that preserves raw data integrity while eliminating invalid transactions, duplicates, and unparseable records.
2. **Dimensional Data Modelling (Star Schema):** Normalize transactional flat data into a 3NF/Kimball star schema consisting of `dim_date`, `dim_customer`, `dim_product`, `dim_geography`, and `fact_sales` tailored for Oracle Database OLAP processing.
3. **Core Metric Reconciliation:** Calculate and mathematically reconcile all critical executive KPIs across Python, Oracle SQL, and Power BI layers, maintaining a cross-layer discrepancy threshold of <0.1% (achieved 0.0000%).
4. **Advanced Analytical Querying:** Author enterprise-grade SQL utilizing Oracle analytic window functions (`RANK`, `DENSE_RANK`, `LAG`, `LEAD`, `SUM OVER`, `NTILE`) to analyze regional market share, customer lifetime value quintiles, and month-over-month growth.
5. **Interactive Business Intelligence:** Deliver multi-page dashboard reporting via Streamlit and Power BI featuring multi-criteria slicing (Date range, Market, Region, Category, Segment) and granular drill-downs from macroeconomic KPIs down to individual order lines.
6. **Automated Quality Assurance:** Establish an automated testing suite comprising comprehensive test classes covering dataset loading, missing value handling, duplicate detection, date parsing, calculations, and reconciliation.
