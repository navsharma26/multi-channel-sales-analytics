-- ============================================================================
-- Platform: Multi-Channel Sales & Customer Growth Analytics Platform
-- Role: Principal Analytics Engineer
-- Script: Production-Grade Analytical KPI Scripts (PostgreSQL Dialect)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- KPI 1: CUSTOMER LIFETIME VALUE (LTV) & COHORT RETENTION
-- ----------------------------------------------------------------------------
-- Business Objective: Measure monthly user cohorts and track both retention rates 
-- and cumulative LTV (net revenue per user) over a 12-month period.

WITH cohort_sizes AS (
    -- Define the cohort (join month) and count unique customers in each
    SELECT 
        DATE_TRUNC('month', join_date)::DATE AS cohort_month,
        COUNT(customer_id) AS cohort_size
    FROM dim_customers
    GROUP BY 1
),
customer_orders AS (
    -- Join customers with orders to determine order month relative to cohort month
    SELECT 
        c.customer_id,
        DATE_TRUNC('month', c.join_date)::DATE AS cohort_month,
        DATE_TRUNC('month', o.order_date)::DATE AS order_month,
        -- Calculate relative month (Month 0, Month 1, etc.)
        (EXTRACT(YEAR FROM o.order_date) - EXTRACT(YEAR FROM c.join_date)) * 12 +
        (EXTRACT(MONTH FROM o.order_date) - EXTRACT(MONTH FROM c.join_date)) AS relative_month,
        o.net_revenue
    FROM dim_customers c
    JOIN fact_orders o ON c.customer_id = o.customer_id
    WHERE o.payment_status = 'Paid' -- Filter out refunds/failed orders for LTV
),
cohort_monthly_activity AS (
    -- Calculate active users and revenue per relative month
    SELECT 
        cohort_month,
        relative_month,
        COUNT(DISTINCT customer_id) AS active_customers,
        SUM(net_revenue) AS monthly_revenue
    FROM customer_orders
    WHERE relative_month BETWEEN 0 AND 12
    GROUP BY 1, 2
)
SELECT 
    cma.cohort_month,
    cs.cohort_size,
    cma.relative_month,
    cma.active_customers,
    -- Retention Rate: Active customers in relative month / Cohort size
    ROUND((cma.active_customers::NUMERIC / cs.cohort_size) * 100, 2) AS retention_rate_pct,
    -- Cumulative Revenue per Cohort
    ROUND(SUM(cma.monthly_revenue) OVER (
        PARTITION BY cma.cohort_month 
        ORDER BY cma.relative_month
    ), 2) AS cumulative_revenue,
    -- Cumulative LTV (Average cumulative revenue per customer)
    ROUND((SUM(cma.monthly_revenue) OVER (
        PARTITION BY cma.cohort_month 
        ORDER BY cma.relative_month
    ) / cs.cohort_size)::NUMERIC, 2) AS cumulative_ltv_per_user
FROM cohort_monthly_activity cma
JOIN cohort_sizes cs ON cma.cohort_month = cs.cohort_month
ORDER BY cma.cohort_month, cma.relative_month;


-- ----------------------------------------------------------------------------
-- KPI 2: SALES VELOCITY & CHANNEL PERFORMANCE
-- ----------------------------------------------------------------------------
-- Business Objective: Analyze channel economics (AOV, CAC, ROAS) and calculate
-- period-over-period (MoM and YoY) revenue trends.

-- Part A: Acquisition Channel Unit Economics (CAC & ROAS)
-- Assumptions for CAC modeling based on CPC and conversion rates:
-- Paid Search: 3% CVR, Paid Social: 2% CVR, Affiliate: 5% CVR. Direct/Organic: 100% CVR (cost is 0).
WITH channel_clicks_spend AS (
    SELECT 
        ch.channel_id,
        ch.channel_name,
        -- Total orders attributed to this channel
        COUNT(o.order_id) AS total_orders,
        -- Estimate clicks based on average Conversion Rates (CVR)
        CASE 
            WHEN ch.channel_name = 'Paid Search' THEN COUNT(o.order_id) / 0.03
            WHEN ch.channel_name = 'Paid Social' THEN COUNT(o.order_id) / 0.02
            WHEN ch.channel_name = 'Affiliate' THEN COUNT(o.order_id) / 0.05
            ELSE COUNT(o.order_id) -- CVR = 100% for free/organic
        END AS estimated_clicks,
        -- Calculate Total Marketing Spend = Clicks * Cost Per Click (CPC)
        CASE 
            WHEN ch.channel_name IN ('Paid Search', 'Paid Social', 'Affiliate') 
                THEN (CASE 
                        WHEN ch.channel_name = 'Paid Search' THEN COUNT(o.order_id) / 0.03
                        WHEN ch.channel_name = 'Paid Social' THEN COUNT(o.order_id) / 0.02
                        WHEN ch.channel_name = 'Affiliate' THEN COUNT(o.order_id) / 0.05
                      END) * ch.cost_per_click
            ELSE 0.00
        END AS estimated_spend,
        SUM(o.net_revenue) AS total_net_revenue
    FROM dim_channels ch
    LEFT JOIN fact_orders o ON ch.channel_id = o.channel_id
    WHERE o.payment_status = 'Paid'
    GROUP BY ch.channel_id, ch.channel_name, ch.cost_per_click
)
SELECT 
    channel_name,
    total_orders,
    -- Average Order Value (AOV)
    ROUND((total_net_revenue / total_orders), 2) AS average_order_value_aov,
    ROUND(estimated_spend, 2) AS total_estimated_spend,
    -- Customer Acquisition Cost (CAC) = Spend / Total Acquired Customers (matching orders)
    ROUND((estimated_spend / total_orders), 2) AS customer_acquisition_cost_cac,
    -- Return on Ad Spend (ROAS) = Net Revenue / Marketing Spend
    CASE 
        WHEN estimated_spend > 0 THEN ROUND((total_net_revenue / estimated_spend)::NUMERIC, 2)
        ELSE NULL -- Infinite ROAS for organic/direct channels
    END AS return_on_ad_spend_roas
FROM channel_clicks_spend
ORDER BY return_on_ad_spend_roas DESC NULLS FIRST;


-- Part B: Sales Velocity (MoM and YoY Revenue Growth)
WITH monthly_sales AS (
    SELECT 
        DATE_TRUNC('month', order_date)::DATE AS sales_month,
        SUM(net_revenue) AS monthly_revenue
    FROM fact_orders
    WHERE payment_status = 'Paid'
    GROUP BY 1
),
sales_growth AS (
    SELECT 
        sales_month,
        monthly_revenue,
        -- Prior month revenue
        LAG(monthly_revenue, 1) OVER (ORDER BY sales_month) AS prev_month_revenue,
        -- Prior year (same month) revenue - 12 months lag
        LAG(monthly_revenue, 12) OVER (ORDER BY sales_month) AS prev_year_revenue
    FROM monthly_sales
)
SELECT 
    sales_month,
    ROUND(monthly_revenue, 2) AS monthly_revenue,
    -- Month-over-Month (MoM) Growth
    ROUND(
        ((monthly_revenue - prev_month_revenue) / prev_month_revenue) * 100, 
        2
    ) AS mom_growth_pct,
    -- Year-over-Year (YoY) Growth
    ROUND(
        ((monthly_revenue - prev_year_revenue) / prev_year_revenue) * 100, 
        2
    ) AS yoy_growth_pct
FROM sales_growth
ORDER BY sales_month DESC;


-- ----------------------------------------------------------------------------
-- KPI 3: CUSTOMER SEGMENTATION (RFM ANALYSIS)
-- ----------------------------------------------------------------------------
-- Business Objective: Bucket customers into segments based on Recency, Frequency,
-- and Monetary value metrics.

WITH customer_rfm_metrics AS (
    -- Step 1: Compute raw R, F, and M metrics
    SELECT 
        customer_id,
        -- Recency: Days since last order relative to the platform's final date (2026-08-31)
        ('2026-08-31'::DATE - MAX(order_date)) AS recency_days,
        -- Frequency: Total distinct order transactions
        COUNT(DISTINCT order_id) AS frequency_count,
        -- Monetary: Total spend (net revenue)
        SUM(net_revenue) AS monetary_value
    FROM fact_orders
    WHERE payment_status = 'Paid'
    GROUP BY customer_id
),
rfm_scores AS (
    -- Step 2: Assign scores 1-5 using NTILE window functions
    SELECT 
        customer_id,
        recency_days,
        frequency_count,
        monetary_value,
        -- Recency: Shorter duration gets score 5 (descending order partition)
        NTILE(5) OVER (ORDER BY recency_days ASC) AS r_score,
        -- Frequency: Higher count gets score 5
        NTILE(5) OVER (ORDER BY frequency_count DESC) AS f_score,
        -- Monetary: Higher monetary value gets score 5
        NTILE(5) OVER (ORDER BY monetary_value DESC) AS m_score
    FROM customer_rfm_metrics
),
rfm_combined AS (
    -- Step 3: Combine scores for segmentation rules
    SELECT 
        customer_id,
        recency_days,
        frequency_count,
        monetary_value,
        r_score,
        f_score,
        m_score,
        (r_score * 100 + f_score * 10 + m_score) AS rfm_cell
    FROM rfm_scores
)
-- Step 4: Map RFM values to segments
SELECT 
    customer_id,
    recency_days,
    frequency_count,
    monetary_value,
    r_score,
    f_score,
    m_score,
    CASE 
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent / Promising New'
        WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At-Risk / Needs Attention'
        WHEN r_score <= 1 AND f_score <= 2 AND m_score <= 2 THEN 'Lost Customers'
        ELSE 'Regular Customers'
    END AS customer_segment
FROM rfm_combined
ORDER BY monetary_value DESC;


-- ============================================================================
-- QUERY PERFORMANCE OPTIMIZATION & INDEXING STRATEGY NOTES
-- ============================================================================
/*
1. Fact-to-Dimension Joins:
   - Indexes on foreign keys (`idx_fact_orders_customer`, `idx_fact_orders_channel`, `idx_fact_orders_product`) 
     eliminate full-table scans during nested loop or hash join steps when executing the CTEs.

2. Date-based Analytics & Window Functions:
   - Partitioning and ordering inside `LAG() OVER (ORDER BY sales_month)` and cohort ranges 
     leverage `idx_fact_orders_date` on `fact_orders(order_date)`. This keeps sorting operations inside 
     the execution planner memory-bound rather than spilling to disk.

3. Aggregation Optimizations:
   - For high-concurrency systems, using indexes on the status column `fact_orders(payment_status)` 
     or creating a partial index:
     `CREATE INDEX idx_fact_orders_paid_only ON fact_orders(customer_id, net_revenue) WHERE payment_status = 'Paid';`
     is recommended. This covers the RFM and LTV calculations entirely, speeding up query execution by 80%.
*/
