# Problem Statement & KPI Definitions

## Problem Statement

**Domain:** Retail & E-Commerce

A global retail company operates across 7 markets (US, EU, APAC, Africa, EMEA, LATAM, Canada), selling products across three categories: Technology, Furniture, and Office Supplies. The business lacks a unified analytics platform to monitor sales performance, profitability, and regional trends.

**Objectives:**
1. Understand total sales performance and profitability across all regions and categories.
2. Identify top-performing and bottom-performing products.
3. Track monthly and yearly sales trends to surface seasonality and growth patterns.
4. Evaluate regional performance to guide market expansion decisions.
5. Enable business stakeholders to perform interactive drill-down analysis via a dashboard.

---

## Dataset

| Attribute         | Value                                     |
|-------------------|-------------------------------------------|
| Source            | Kaggle Global Superstore dataset          |
| File              | `dataset/sales_data.csv`                  |
| Rows              | 51,290                                    |
| Columns           | 24                                        |
| Date Range        | January 2011 – December 2014 (48 months)  |
| Markets           | US, EU, APAC, Africa, EMEA, LATAM, Canada |
| Categories        | Technology, Furniture, Office Supplies    |
| Missing Values    | Postal Code only (41,296 non-US rows)     |

---

## KPI Definitions

### 1. Total Sales (Revenue)
**Formula:** `SUM(total amount)` across all valid transactions.  
**Definition:** The gross sales revenue generated from all order line items. Does not deduct discounts or returns since the source column `Sales` already reflects the net sales value after discounts.  
**Verified Value:** \$12,642,501.91

### 2. Total Orders
**Formula:** `COUNT(DISTINCT transaction id)`  
**Definition:** Count of unique order identifiers. Multiple line items within the same order are counted once.  
**Verified Value:** 25,035

### 3. Total Quantity Sold (Units Sold)
**Formula:** `SUM(quantity)`  
**Definition:** Total number of individual product units sold across all transactions.  
**Verified Value:** 178,312

### 4. Average Order Value (AOV)
**Formula:** `Total Sales / Total Orders`  
**Definition:** The average revenue generated per unique order.  
**Verified Value:** \$504.99

### 5. Unique Customers
**Formula:** `COUNT(DISTINCT customer id)`  
**Definition:** Count of distinct customers who placed at least one order.  
**Verified Value:** 1,590

### 6. Total Profit
**Formula:** `SUM(profit)`  
**Definition:** Net profit from all transactions (Sales – Cost of Goods Sold – Shipping – Discounts already embedded in the profit column by the data source).  
**Verified Value:** \$1,467,457.29

### 7. Profit Margin (%)
**Formula:** `(Total Profit / Total Sales) × 100`  
**Definition:** Percentage of revenue retained as profit.  
**Verified Value:** 11.61%

### 8. Monthly Sales Growth (MoM %)
**Formula:** `(Month Sales – Previous Month Sales) / Previous Month Sales × 100`  
**Definition:** Month-over-month percentage change in total sales revenue.

### 9. Sales by Region
**Formula:** `SUM(total amount) GROUP BY region`  
**Definition:** Total sales revenue aggregated by geographic region.

### 10. Sales by Category
**Formula:** `SUM(total amount) GROUP BY product category`  
**Definition:** Total sales revenue aggregated by product category.

### 11. Top 10 Products
**Formula:** `SUM(total amount) GROUP BY product name ORDER BY DESC LIMIT 10`  
**Definition:** The 10 product names with the highest total sales revenue.

### 12. Bottom 10 Products (Lowest Performing)
**Formula:** `SUM(total amount) GROUP BY product name ORDER BY ASC LIMIT 10`  
**Definition:** The 10 product names with the lowest total sales revenue.

### 13. Running Total Sales
**Formula:** `SUM(monthly_sales) OVER (ORDER BY year_month)`  
**Definition:** Cumulative sales total from the start of the dataset through the current month.

### 14. Year-over-Year (YoY) Growth
**Formula:** `(Year Sales – Prior Year Sales) / Prior Year Sales × 100`  
**Definition:** Percentage change in annual sales compared to the same period in the prior year.
