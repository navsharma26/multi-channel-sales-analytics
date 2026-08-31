# Multi-Channel Sales & Customer Growth Analytics Platform

[![SQL](https://img.shields.io/badge/SQL-PostgreSQL-blue.svg)](https://www.postgresql.org/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Library-Pandas-orange.svg)](https://pandas.pydata.org/)
[![Matplotlib](https://img.shields.io/badge/Library-Matplotlib-green.svg)](https://matplotlib.org/)
[![Seaborn](https://img.shields.io/badge/Library-Seaborn-cyan.svg)](https://seaborn.pydata.org/)
[![PowerBI](https://img.shields.io/badge/Dashboard-Power%20BI-yellow.svg)](https://powerbi.microsoft.com/)
[![Streamlit](https://img.shields.io/badge/Live-Streamlit%20Dashboard-FF4B4B.svg)](https://multi-channel-sales-analytics-emfaxgvsdchas68dkj82kr.streamlit.app/)

**🔗 Deployed Live Dashboard**: [Interact with the Live Dashboard App](https://multi-channel-sales-analytics-emfaxgvsdchas68dkj82kr.streamlit.app/)

An enterprise-grade, end-to-end analytics platform designed to model, analyze, and visualize customer growth, sales velocity, and unit economics across multi-channel e-commerce acquisition touchpoints.

---

## 1. Executive Summary & Business Requirements Document (BRD)

### Business Problem Statement
Modern multi-channel retail organizations struggle to align marketing expenditures (Paid Social, Paid Search, Affiliates) with downstream customer performance (LTV, return rates, cohort retention). Fragmented data structures result in sub-optimal ad-spend allocation, high customer acquisition costs (CAC), and unmonitored customer churn. 

### Project Objectives
* **Star-Schema Optimization**: Design a clean, scalable analytical data warehouse schema in PostgreSQL.
* **Customer Acquisition Cost (CAC) & ROAS Alignment**: Calculate unit economics for paid vs. organic channels.
* **Predictive Cohort Diagnostics**: Map customer retention curves over 12 months to isolate drop-offs.
* **Interactive Dashboards**: Build executive-ready layout specs and DAX measures for Power BI dashboards.

### Target Stakeholder Personas
* **Chief Marketing Officer (CMO)**: Seeks optimization of ROAS and CAC reduction.
* **VP of Sales & Growth**: Focused on sales velocity, AOV, and cohort lifetime value (LTV).
* **Head of Customer Success**: Monitors return/refund rates and churn mitigation.

### Primary Success Metrics (KPIs)
* **Return on Ad Spend (ROAS)**: Target $\ge 4.0\text{x}$ on paid channels.
* **Customer Retention Rate**: Target $\ge 20\%$ at Month 12.
* **Net Margin**: Target $\ge 40\%$ across all product categories.

---

## 2. Technical Architecture & Data Pipeline

The platform leverages a modular data architecture:

```mermaid
graph TD
    A[Python: Pandas/NumPy/Faker] -->|Synthesizes 55,000+ Transactions| B(CSV Flat Files)
    B -->|Ingestion & ETL| C[(PostgreSQL Warehouse)]
    C -->|Analytical KPI Aggregations| D[SQL Queries: LTV & RFM Window Functions]
    C -->|Exploratory Data Analysis| E[Jupyter Notebook: Seaborn & Matplotlib]
    D & E -->|Visual Spec & DAX Measures| F[Power BI / Tableau Dashboards]
```

### Relational Star-Schema Design
The database structure is optimized for analytics and star-schema querying:

* **`fact_orders`**: Transacts order details, units, gross/net sales, discounts, and order dates.
* **`dim_customers`**: Captures join dates, regional profiles, and acquisition channels.
* **`dim_products`**: Details categories, unit costs, and retail prices.
* **`dim_channels`**: Contains acquisition costs (CPC) and channel categorization.

---

## 3. Strategic Business Recommendations

Based on the generated datasets and exploratory analysis, we recommend:

1. **Optimize Paid Social Spend (CAC vs. Return Rates)**
   * *Insight*: Paid Social (`CH004`) exhibits the highest return rate (10%) and elevated CAC due to a high cost-per-click ($0.85).
   * *Action*: Reallocate 15% of the Paid Social budget to Paid Search (`CH003`) and Affiliate (`CH005`) networks which demonstrate stable AOV and a 30% lower refund frequency.
2. **Re-engagement Playbooks for "At-Risk" Cohorts**
   * *Insight*: Cohort retention drops steeply in Month 3 and Month 4 (from ~45% to <18%). 
   * *Action*: Automate email remarketing and personalized loyalty incentives for customers when they cross the 90-day mark without a repeat transaction.
3. **Discount Sensitivity vs. Margin Preservation**
   * *Insight*: High discount rates (up to 25%) during Q4 (November/Diwali) drive volume but cause a 12% margin compression on lower-tier products.
   * *Action*: Enforce category-level discount floors (max 10% discount on margins lower than 35%, e.g., low-tier Electronics) while preserving promotional discounts for high-margin Apparel.

---

## 4. Project Structure & Setup Guide

### Repository Directory
* [`schema.sql`](file:///Users/navneetsharma/Multi-Channel%20Sales%20%26%20Customer%20Growth%20Analytics%20Platform/schema.sql): PostgreSQL database setup scripts.
* [`generate_data.py`](file:///Users/navneetsharma/Multi-Channel%20Sales%20%26%20Customer%20Growth%20Analytics%20Platform/generate_data.py): Python script synthesizing 55,000+ customer records.
* [`kpis.sql`](file:///Users/navneetsharma/Multi-Channel%20Sales%20%26%20Customer%20Growth%20Analytics%20Platform/kpis.sql): Query scripts for Cohorts, Sales growth, and RFM segmentation.
* [`eda_notebook.ipynb`](file:///Users/navneetsharma/Multi-Channel%20Sales%20%26%20Customer%20Growth%20Analytics%20Platform/eda_notebook.ipynb): Detailed Jupyter notebook containing Python data visualizations.
* [`dashboard_spec.md`](file:///Users/navneetsharma/Multi-Channel%20Sales%20&%20Customer%20Growth%20Analytics%20Platform/dashboard_spec.md): Specifications, layout, and DAX scripts for Power BI dashboards.
* [`exports/`](file:///Users/navneetsharma/Multi-Channel%20Sales%20&%20Customer%20Growth%20Analytics%20Platform/exports): Visual chart exports (funnels, return rates, outliers).

### Setup Instructions

1. **Clone the Repository & Environment Setup**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install pandas numpy Faker matplotlib seaborn
   ```
2. **Synthesize Datasets**:
   ```bash
   python3 generate_data.py
   ```
   This generates four CSV datasets: `dim_channels.csv`, `dim_products.csv`, `dim_customers.csv`, and `fact_orders.csv`.
3. **Ingest to PostgreSQL**:
   * Open psql console:
     ```sql
     CREATE DATABASE sales_analytics;
     \c sales_analytics
     \i schema.sql
     ```
   * Import CSVs into corresponding tables (using `\copy` command in psql).
4. **Execute Analytics Scripts**:
   * Open and run the Jupyter notebook `eda_notebook.ipynb` or execute the script directly:
     ```bash
     python3 eda_analysis.py
     ```
