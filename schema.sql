-- PostgreSQL DDL Script for Multi-Channel Sales & Customer Growth Analytics Platform
-- Star-Schema Design

-- 1. Create Dimension Tables

CREATE TABLE dim_customers (
    customer_id VARCHAR(50) PRIMARY KEY,
    join_date DATE NOT NULL,
    region VARCHAR(100) NOT NULL,
    acquisition_channel VARCHAR(50) NOT NULL,
    segment VARCHAR(50) NOT NULL
);

CREATE TABLE dim_channels (
    channel_id VARCHAR(50) PRIMARY KEY,
    channel_name VARCHAR(100) NOT NULL,
    cost_per_click NUMERIC(10, 2) NOT NULL
);

CREATE TABLE dim_products (
    product_id VARCHAR(50) PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    unit_cost NUMERIC(10, 2) NOT NULL,
    retail_price NUMERIC(10, 2) NOT NULL
);

-- 2. Create Fact Table

CREATE TABLE fact_orders (
    order_id VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    order_date DATE NOT NULL,
    channel_id VARCHAR(50) NOT NULL,
    product_id VARCHAR(50) NOT NULL,
    units_sold INTEGER NOT NULL CHECK (units_sold > 0),
    gross_sales NUMERIC(12, 2) NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    net_revenue NUMERIC(12, 2) NOT NULL,
    payment_status VARCHAR(50) NOT NULL,
    
    CONSTRAINT fk_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    CONSTRAINT fk_channel FOREIGN KEY (channel_id) REFERENCES dim_channels(channel_id),
    CONSTRAINT fk_product FOREIGN KEY (product_id) REFERENCES dim_products(product_id)
);

-- 3. Create Analytical Indexes

-- Indexes on foreign keys for fast joins
CREATE INDEX idx_fact_orders_customer ON fact_orders(customer_id);
CREATE INDEX idx_fact_orders_channel ON fact_orders(channel_id);
CREATE INDEX idx_fact_orders_product ON fact_orders(product_id);

-- Date index for time-series analysis (e.g., seasonality, Q4 trends)
CREATE INDEX idx_fact_orders_date ON fact_orders(order_date);

-- Dimension indexes for filtering
CREATE INDEX idx_dim_customers_segment ON dim_customers(segment);
CREATE INDEX idx_dim_customers_region ON dim_customers(region);
CREATE INDEX idx_dim_products_category ON dim_products(category);
