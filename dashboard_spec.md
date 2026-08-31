# Power BI Dashboard Specification & DAX Implementation Guide
## Multi-Channel Sales & Customer Growth Analytics Platform

This guide provides the complete BI Solution Architecture specifications to implement the final interactive dashboard in Power BI or Tableau.

---

## 1. Power BI DAX Measures

Ensure you have a standard Date Table (named `dim_calendar` here) connected to `fact_orders[order_date]` on `dim_calendar[date]` to support time-intelligence functions.

### Total Revenue
```dax
Total Revenue = 
SUM(fact_orders[net_revenue])
```

### Total Cost of Goods Sold (COGS)
```dax
Total COGS = 
SUMX(
    fact_orders,
    fact_orders[units_sold] * RELATED(dim_products[unit_cost])
)
```

### Net Margin %
```dax
Net Margin % = 
VAR NetProfit = [Total Revenue] - [Total COGS]
RETURN
DIVIDE(NetProfit, [Total Revenue], 0)
```

### Average Order Value (AOV)
```dax
AOV = 
DIVIDE(
    [Total Revenue],
    DISTINCTCOUNT(fact_orders[order_id]),
    0
)
```

### Month-over-Month (MoM) Revenue Growth %
```dax
MoM Growth % = 
VAR CurrentRevenue = [Total Revenue]
VAR PriorRevenue = 
    CALCULATE(
        [Total Revenue],
        DATEADD(dim_calendar[date], -1, MONTH)
    )
RETURN
DIVIDE(CurrentRevenue - PriorRevenue, PriorRevenue, 0)
```

### Rolling 90-Day Active Customers
```dax
Rolling 90-Day Active Customers = 
CALCULATE(
    DISTINCTCOUNT(fact_orders[customer_id]),
    DATESINPERIOD(
        dim_calendar[date],
        LASTDATE(dim_calendar[date]),
        -90,
        DAY
    ),
    fact_orders[payment_status] = "Paid"
)
```

---

## 2. Dashboard Wireframe & Layout Guide

Use a cohesive dark or corporate theme (e.g., Deep Charcoal `#1F2022`, Ice Blue `#EAF2F8`, Accent Blue `#0078D4`, and Accent Orange `#E67E22` for warnings/refunds).

### Page 1: Executive Overview
* **Goal**: Provide the C-suite with a snapshot of overall performance, growth metrics, and high-performing channels.
* **Layout Grid**:
  ```
  +-----------------------------------------------------------------------------------+
  |  [Slicers Panel] Date Range | Region | Segment                                     |
  +-----------------------------------------------------------------------------------+
  | [KPI Card]          | [KPI Card]          | [KPI Card]          | [KPI Card]      |
  | Total Revenue ($)   | Net Margin %        | AOV ($)             | MoM Growth %    |
  +---------------------+---------------------+---------------------+-----------------+
  | [Line Chart: Revenue Trend Line] (YoY Dynamic Comparison Toggle)                 |
  | - X-Axis: Year-Month | Y-Axis: Total Revenue                                      |
  +-------------------------------------------+---------------------------------------+
  | [Bar Chart: Acquisition Channels]         | [Table: Region Performance]           |
  | - Y-Axis: Channel                         | - Region | Total Sales | Returns %   |
  | - X-Axis: Net Revenue & CAC               |                                       |
  +-------------------------------------------+---------------------------------------+
  ```

### Page 2: Cohort & Retention Analysis
* **Goal**: Assess customer loyalty, churn, and cohort longevity.
* **Layout Grid**:
  ```
  +-----------------------------------------------------------------------------------+
  |  [Slicers Panel] Acquisition Channel | Customer Segment                           |
  +-----------------------------------------------------------------------------------+
  | [Matrix Visual: Cohort Retention Heatmap]                                         |
  | - Rows: Cohort Month (Join Date)                                                  |
  | - Columns: Month 0, Month 1, ..., Month 12                                        |
  | - Values: Active Customers % (Conditional formatting: Light Blue to Deep Blue)     |
  +-------------------------------------------+---------------------------------------+
  | [Donut Chart: Churn Risk distribution]    | [Bar Chart: LTV Progression]          |
  | - Segments: Champions, Loyal, At-Risk, etc| - Cumulative Net Revenue over Time    |
  +-------------------------------------------+---------------------------------------+
  ```

### Page 3: Product & Funnel Performance
* **Goal**: Track conversion drop-off points, check inventory health, and discount sensitivity.
* **Layout Grid**:
  ```
  +-----------------------------------------------------------------------------------+
  |  [Slicers Panel] Product Category | Payment Status                                |
  +-----------------------------------------------------------------------------------+
  | [Funnel Visual: Checkout Funnel]                                                  |
  | - Stages: Add to Cart -> Checkout Initiated -> Order Completed -> Paid            |
  +-------------------------------------------+---------------------------------------+
  | [Scatter Plot: Margin vs. Discount]       | [Clustered Bar: Product Margins]      |
  | - X-Axis: Average Discount Rate           | - Y-Axis: Category                    |
  | - Y-Axis: Net Margin %                    | - X-Axis: Gross Sales & Net Profit    |
  | - Dots: Product IDs                       |                                       |
  +-------------------------------------------+---------------------------------------+
  ```

---

## 3. Interactive Filtering & Slicer Configurations

Configure a collapsible Slicer Panel on the left or top of all report pages with the following behaviors:
1. **Date Range**: Slider format using `dim_calendar[date]`. Set to affect all visual trends.
2. **Region**: Multi-select dropdown (`dim_customers[region]`).
3. **Acquisition Channel**: Horizontal button tiles (`dim_channels[channel_name]`) to quickly segment digital channels.
4. **Product Category**: Dropdown list (`dim_products[category]`).
5. **Cross-Filtering Behavior**: Ensure selection on the **Acquisition Channel** slicer dynamically filters the cohort retention heatmap to compare paid vs. organic cohorts.
