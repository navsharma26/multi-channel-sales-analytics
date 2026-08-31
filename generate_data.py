import os
import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta

# Set random seed for reproducibility
np.random.seed(42)
fake = Faker()
Faker.seed(42)

# Define output folder
output_dir = "/Users/navneetsharma/Multi-Channel Sales & Customer Growth Analytics Platform"
os.makedirs(output_dir, exist_ok=True)

print("Starting synthetic data generation...")

# ----------------------------------------------------
# 1. Generate Dimension: dim_channels
# ----------------------------------------------------
channels_data = [
    {"channel_id": "CH001", "channel_name": "Direct", "cost_per_click": 0.00},
    {"channel_id": "CH002", "channel_name": "Organic Search", "cost_per_click": 0.00},
    {"channel_id": "CH003", "channel_name": "Paid Search", "cost_per_click": 1.25},
    {"channel_id": "CH004", "channel_name": "Paid Social", "cost_per_click": 0.85},
    {"channel_id": "CH005", "channel_name": "Affiliate", "cost_per_click": 0.40}
]
df_channels = pd.DataFrame(channels_data)
df_channels.to_csv(os.path.join(output_dir, "dim_channels.csv"), index=False)
print(f"Generated dim_channels: {len(df_channels)} rows")

# ----------------------------------------------------
# 2. Generate Dimension: dim_products
# ----------------------------------------------------
categories = {
    "Electronics": (50.00, 500.00, 0.40),  # Min cost, max cost, average margin
    "Apparel": (10.00, 80.00, 0.60),
    "Home & Kitchen": (15.00, 150.00, 0.45),
    "Books": (5.00, 30.00, 0.50),
    "Beauty & Health": (8.00, 60.00, 0.55)
}

products_list = []
product_id_counter = 1
for category, (min_cost, max_cost, margin) in categories.items():
    # Create 10 products per category
    for i in range(10):
        prod_id = f"PRD{product_id_counter:03d}"
        unit_cost = round(np.random.uniform(min_cost, max_cost), 2)
        # Retail price = cost / (1 - margin), adding some random variance
        retail_price = round(unit_cost / (1 - (margin + np.random.uniform(-0.05, 0.05))), 2)
        if retail_price <= unit_cost:
            retail_price = round(unit_cost * 1.5, 2)
        
        products_list.append({
            "product_id": prod_id,
            "category": category,
            "unit_cost": unit_cost,
            "retail_price": retail_price
        })
        product_id_counter += 1

df_products = pd.DataFrame(products_list)
df_products.to_csv(os.path.join(output_dir, "dim_products.csv"), index=False)
print(f"Generated dim_products: {len(df_products)} rows")

# ----------------------------------------------------
# 3. Generate Dimension: dim_customers
# ----------------------------------------------------
num_customers = 8000
regions = ["North", "South", "East", "West", "Central"]
customer_segments = ["Consumer", "Corporate", "Home Office"]
acquisition_channels = df_channels["channel_id"].tolist()
# Acquisition distribution probabilities
channel_probs = [0.20, 0.25, 0.25, 0.20, 0.10] 

customers_list = []
start_date = datetime(2023, 1, 1)
end_date = datetime(2026, 8, 31)
date_range_days = (end_date - start_date).days

for i in range(1, num_customers + 1):
    cust_id = f"CUST{i:05d}"
    # Customers join over time
    join_days = np.random.randint(0, date_range_days)
    join_date = start_date + timedelta(days=join_days)
    
    region = np.random.choice(regions)
    acq_channel = np.random.choice(acquisition_channels, p=channel_probs)
    segment = np.random.choice(customer_segments, p=[0.70, 0.20, 0.10])
    
    customers_list.append({
        "customer_id": cust_id,
        "join_date": join_date.strftime("%Y-%m-%d"),
        "region": region,
        "acquisition_channel": acq_channel,
        "segment": segment
    })

df_customers = pd.DataFrame(customers_list)
df_customers.to_csv(os.path.join(output_dir, "dim_customers.csv"), index=False)
print(f"Generated dim_customers: {len(df_customers)} rows")

# ----------------------------------------------------
# 4. Generate Fact Table: fact_orders
# ----------------------------------------------------
num_orders = 55000
orders_list = []

# Convert join_date in customers to datetime for comparison
df_customers['join_date_dt'] = pd.to_datetime(df_customers['join_date'])

# Helper arrays for quick lookups
cust_ids = df_customers['customer_id'].values
cust_join_dates = df_customers['join_date_dt'].values
cust_acq_channels = df_customers['acquisition_channel'].values

prod_ids = df_products['product_id'].values
prod_retail_prices = df_products['retail_price'].values
prod_unit_costs = df_products['unit_cost'].values

channel_ids = df_channels['channel_id'].values

# Order volume seasonality profile by month
# 1 = Jan, ..., 12 = Dec. Diwali is usually Oct/Nov. Q4 generally spikes.
seasonality_factors = {
    1: 0.8, 2: 0.75, 3: 0.9, 4: 0.95, 5: 1.0, 6: 0.9,
    7: 0.85, 8: 0.9, 9: 1.1, 10: 1.4, 11: 1.8, 12: 1.6  # Nov spike for Diwali/holiday season
}

# Generate candidate order dates matching the seasonality curve
print("Generating order dates based on seasonality...")
candidate_dates = []
current_date = datetime(2024, 1, 1)
end_order_date = datetime(2026, 8, 31)

# Generate a pool of dates weighted by month seasonality
date_weights = []
dates_pool = []
temp_date = current_date
while temp_date <= end_order_date:
    month = temp_date.month
    # Add weight based on seasonality
    weight = seasonality_factors[month]
    dates_pool.append(temp_date)
    date_weights.append(weight)
    temp_date += timedelta(days=1)

date_weights = np.array(date_weights)
date_weights = date_weights / date_weights.sum()

# Sample order dates from the pool
sampled_dates = np.random.choice(dates_pool, size=num_orders, p=date_weights)
sampled_dates.sort()  # Chronological order

print("Generating order records...")
# Keep track of orders per customer to simulate churn/loyalty
customer_order_counts = {}

for order_idx in range(num_orders):
    order_date = sampled_dates[order_idx]
    order_id = f"ORD{order_idx + 1:06d}"
    
    # Select customer who has already joined by order_date
    valid_cust_indices = np.where(cust_join_dates <= pd.Timestamp(order_date))[0]
    if len(valid_cust_indices) == 0:
        # Fallback to a random customer and adjust their join date
        cust_idx = np.random.randint(0, len(df_customers))
        df_customers.loc[cust_idx, 'join_date'] = (order_date - timedelta(days=2)).strftime("%Y-%m-%d")
        df_customers.loc[cust_idx, 'join_date_dt'] = pd.Timestamp(order_date - timedelta(days=2))
        cust_join_dates[cust_idx] = pd.Timestamp(order_date - timedelta(days=2))
    else:
        cust_idx = np.random.choice(valid_cust_indices)
        
    customer_id = cust_ids[cust_idx]
    customer_acq_channel = cust_acq_channels[cust_idx]
    
    # Channel of this order: mostly customer's acquisition channel, but 30% chance it's another channel
    if np.random.rand() < 0.70:
        channel_id = customer_acq_channel
    else:
        channel_id = np.random.choice(channel_ids)
        
    # Product selection
    prod_idx = np.random.randint(0, len(df_products))
    product_id = prod_ids[prod_idx]
    retail_price = prod_retail_prices[prod_idx]
    
    # Units sold (mostly 1, sometimes more)
    units_sold = int(np.random.choice([1, 2, 3, 4, 5], p=[0.70, 0.18, 0.07, 0.03, 0.02]))
    
    gross_sales = round(units_sold * retail_price, 2)
    
    # Seasonality and channel influence discounts
    month = order_date.month
    discount_pct = 0.0
    if month in [10, 11, 12]: # Diwali / Q4 sale
        discount_pct = np.random.choice([0.10, 0.15, 0.20, 0.25], p=[0.40, 0.30, 0.20, 0.10])
    elif channel_id in ["CH004", "CH005"]: # Paid Social & Affiliate get more coupons
        discount_pct = np.random.choice([0.0, 0.05, 0.10], p=[0.50, 0.30, 0.20])
    else:
        discount_pct = np.random.choice([0.0, 0.05], p=[0.85, 0.15])
        
    discount_amount = round(gross_sales * discount_pct, 2)
    net_revenue = round(gross_sales - discount_amount, 2)
    
    # Payment status (Paid, Refunded, Cancelled, Failed)
    # Organic & Direct channels have lower return rates. Paid Social has highest return rate.
    if channel_id == "CH004": # Paid Social
        pay_status = np.random.choice(["Paid", "Refunded", "Cancelled", "Failed"], p=[0.80, 0.10, 0.06, 0.04])
    elif channel_id == "CH005": # Affiliate
        pay_status = np.random.choice(["Paid", "Refunded", "Cancelled", "Failed"], p=[0.84, 0.08, 0.05, 0.03])
    else: # Direct/Organic/Paid Search
        pay_status = np.random.choice(["Paid", "Refunded", "Cancelled", "Failed"], p=[0.90, 0.04, 0.04, 0.02])
        
    orders_list.append({
        "order_id": order_id,
        "customer_id": customer_id,
        "order_date": order_date.strftime("%Y-%m-%d"),
        "channel_id": channel_id,
        "product_id": product_id,
        "units_sold": units_sold,
        "gross_sales": gross_sales,
        "discount_amount": discount_amount,
        "net_revenue": net_revenue,
        "payment_status": pay_status
    })

df_orders = pd.DataFrame(orders_list)

# Save df_customers again in case any join dates were modified
df_customers_clean = df_customers.drop(columns=['join_date_dt'])
df_customers_clean.to_csv(os.path.join(output_dir, "dim_customers.csv"), index=False)

df_orders.to_csv(os.path.join(output_dir, "fact_orders.csv"), index=False)
print(f"Generated fact_orders: {len(df_orders)} rows")
print("Data generation completed successfully!")
