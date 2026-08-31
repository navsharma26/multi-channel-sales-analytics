import pandas as pd
try:
    orders = pd.read_csv('fact_orders.csv')
    print("✅ Verification Success!")
    print(f"- Total orders generated: {len(orders)} rows")
    print(f"- Data date range: {orders['order_date'].min()} to {orders['order_date'].max()}")
    print(f"- Total Net Revenue: ${orders['net_revenue'].sum():,.2f}")
except Exception as e:
    print(f"❌ Error loading data: {e}")
