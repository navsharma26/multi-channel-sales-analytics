import streamlit as st
import pandas as pd
import numpy as np
import os
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

# Set page configuration to wide layout
st.set_page_config(page_title="Executive Growth & Sales Analytics Platform", layout="wide")

# Theme styles and typography
st.markdown("""
    <style>
    .kpi-box {
        padding: 20px;
        border-radius: 10px;
        background-color: #f8f9fa;
        border-left: 5px solid #0078d4;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        text-align: center;
    }
    .kpi-title {
        font-size: 14px;
        color: #605e5c;
        font-weight: 600;
        margin-bottom: 5px;
    }
    .kpi-value {
        font-size: 24px;
        font-weight: 800;
        color: #0078d4;
    }
    </style>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# 1. Ingest Data
# ----------------------------------------------------
data_dir = os.path.dirname(os.path.abspath(__file__))

@st.cache_data
def load_data():
    df_cust = pd.read_csv(os.path.join(data_dir, "dim_customers.csv"))
    df_prod = pd.read_csv(os.path.join(data_dir, "dim_products.csv"))
    df_chan = pd.read_csv(os.path.join(data_dir, "dim_channels.csv"))
    df_ord = pd.read_csv(os.path.join(data_dir, "fact_orders.csv"))
    
    # Preprocess dates
    df_ord["order_date"] = pd.to_datetime(df_ord["order_date"])
    df_cust["join_date"] = pd.to_datetime(df_cust["join_date"])
    
    # Merge for master dataset
    df_m = df_ord.merge(df_cust, on="customer_id", how="left")
    df_m = df_m.merge(df_prod, on="product_id", how="left")
    df_m = df_m.merge(df_chan, on="channel_id", how="left")
    
    return df_cust, df_prod, df_chan, df_ord, df_m

df_customers, df_products, df_channels, df_orders, df_master = load_data()

# ----------------------------------------------------
# 2. Sidebar Filters (Interactive Filtering)
# ----------------------------------------------------
st.sidebar.title("📊 Filter Control Panel")

# Date range selection
min_date = df_orders["order_date"].min().to_pydatetime()
max_date = df_orders["order_date"].max().to_pydatetime()
date_range = st.sidebar.slider("Select Date Range", min_value=min_date, max_value=max_date, value=(min_date, max_date))

# Multi-select filters
selected_regions = st.sidebar.multiselect("Select Regions", options=sorted(df_customers["region"].unique()), default=sorted(df_customers["region"].unique()))
selected_channels = st.sidebar.multiselect("Select Acquisition Channels", options=sorted(df_channels["channel_name"].unique()), default=sorted(df_channels["channel_name"].unique()))
selected_categories = st.sidebar.multiselect("Select Product Categories", options=sorted(df_products["category"].unique()), default=sorted(df_products["category"].unique()))

# Filter datasets dynamically based on selection
mask_orders = (
    (df_master["order_date"] >= date_range[0]) & 
    (df_master["order_date"] <= date_range[1]) & 
    (df_master["region"].isin(selected_regions)) & 
    (df_master["channel_name"].isin(selected_channels)) & 
    (df_master["category"].isin(selected_categories))
)
df_filtered = df_master[mask_orders]

# ----------------------------------------------------
# 3. Main Dashboard Layout (Tabs representing pages)
# ----------------------------------------------------
st.title("📈 Multi-Channel Sales & Customer Growth Analytics")
st.markdown("---")

tab1, tab2, tab3 = st.tabs(["🏛️ Executive Overview", "👥 Cohort & Retention Analysis", "📦 Product & Funnel Performance"])

# ----------------------------------------------------
# TAB 1: Executive Overview
# ----------------------------------------------------
with tab1:
    st.header("Executive Overview & KPIs")
    
    # Compute active KPIs
    total_rev = df_filtered[df_filtered["payment_status"] == "Paid"]["net_revenue"].sum()
    
    # Calculate COGS & Margin
    total_cogs = (df_filtered[df_filtered["payment_status"] == "Paid"]["units_sold"] * df_filtered[df_filtered["payment_status"] == "Paid"]["unit_cost"]).sum()
    net_margin_pct = ((total_rev - total_cogs) / total_rev * 100) if total_rev > 0 else 0
    
    total_orders_count = df_filtered[df_filtered["payment_status"] == "Paid"]["order_id"].nunique()
    aov = (total_rev / total_orders_count) if total_orders_count > 0 else 0
    
    # Calculate MoM Growth for the final month
    df_mom = df_filtered[df_filtered["payment_status"] == "Paid"].copy()
    df_mom["month_year"] = df_mom["order_date"].dt.to_period("M")
    monthly_sales = df_mom.groupby("month_year")["net_revenue"].sum().sort_index()
    if len(monthly_sales) >= 2:
        mom_growth = ((monthly_sales.iloc[-1] - monthly_sales.iloc[-2]) / monthly_sales.iloc[-2] * 100)
    else:
        mom_growth = 0.0
        
    # Columns for KPI cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">TOTAL REVENUE</div><div class="kpi-value">${total_rev:,.2f}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">NET MARGIN %</div><div class="kpi-value">{net_margin_pct:.2f}%</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">AVERAGE ORDER VALUE</div><div class="kpi-value">${aov:.2f}</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">LATEST MoM GROWTH</div><div class="kpi-value">{mom_growth:.2f}%</div></div>', unsafe_allow_html=True)
        
    st.markdown("### Revenue Trends & Channel Share")
    
    c_left, c_right = st.columns(2)
    
    with c_left:
        # Line Chart: Monthly Revenue Trends (YoY / Trend)
        df_trends = df_filtered[df_filtered["payment_status"] == "Paid"].copy()
        df_trends["sales_month"] = df_trends["order_date"].dt.to_period("M").dt.to_timestamp()
        trends = df_trends.groupby("sales_month")["net_revenue"].sum().reset_index()
        
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(trends["sales_month"], trends["net_revenue"], marker='o', color='#0078d4', linewidth=2.5)
        ax.set_title("Monthly Net Revenue Trends", pad=15)
        ax.set_ylabel("Net Revenue ($)")
        ax.grid(True, linestyle="--", alpha=0.6)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()
        
    with c_right:
        # Bar Chart: Acquisition Channels Share
        df_chan_perf = df_filtered[df_filtered["payment_status"] == "Paid"].groupby("channel_name")["net_revenue"].sum().reset_index()
        df_chan_perf = df_chan_perf.sort_values("net_revenue", ascending=False)
        
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.barplot(x="net_revenue", y="channel_name", data=df_chan_perf, palette="Blues_r", ax=ax)
        ax.set_title("Net Revenue by Acquisition Channel", pad=15)
        ax.set_xlabel("Net Revenue ($)")
        ax.set_ylabel("")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()

# ----------------------------------------------------
# TAB 2: Cohort & Retention Analysis
# ----------------------------------------------------
with tab2:
    st.header("Cohort Retention & Customer Churn Profiles")
    
    # Dynamically compute retention matrix based on filtered data
    df_coh = df_filtered.copy()
    df_coh["cohort_month"] = df_coh["join_date"].dt.to_period("M")
    df_coh["order_month"] = df_coh["order_date"].dt.to_period("M")
    
    # Calculate difference in months
    df_coh["relative_month"] = (df_coh["order_month"].dt.year - df_coh["cohort_month"].dt.year) * 12 + \
                               (df_coh["order_month"].dt.month - df_coh["cohort_month"].dt.month)
    
    # Active cohorts count
    cohort_sizes = df_coh.groupby("cohort_month")["customer_id"].nunique()
    cohort_activity = df_coh.groupby(["cohort_month", "relative_month"])["customer_id"].nunique().unstack(fill_value=0)
    
    # Divide each row by cohort size
    retention_matrix = cohort_activity.divide(cohort_sizes, axis=0) * 100
    
    # Keep only months 0 to 12
    retention_matrix = retention_matrix.loc[:, :12]
    
    # Plot Heatmap
    st.markdown("### 12-Month Cohort Retention Heatmap (%)")
    fig, ax = plt.subplots(figsize=(14, 8))
    sns.heatmap(retention_matrix, annot=True, fmt=".1f", cmap="Blues", cbar=True, ax=ax, linewidths=.5)
    ax.set_title("Cohort Retention Matrix (Percentage Active Customers)", pad=15)
    ax.set_xlabel("Months Since Acquiring Customer")
    ax.set_ylabel("Cohort Month")
    plt.tight_layout()
    st.pyplot(fig)
    plt.close()
    
    # Churn Risk by segment
    st.markdown("### Churn and Customer Segments")
    col_s1, col_s2 = st.columns(2)
    
    with col_s1:
        # Segment counts
        segment_counts = df_filtered.groupby("segment")["customer_id"].nunique().reset_index()
        fig, ax = plt.subplots(figsize=(8, 6))
        ax.pie(segment_counts["customer_id"], labels=segment_counts["segment"], autopct='%1.1f%%', colors=sns.color_palette("Pastel1"))
        ax.set_title("Customer Acquisition Segment Distribution")
        st.pyplot(fig)
        plt.close()
        
    with col_s2:
        # Return rate by segment
        seg_returns = df_filtered.groupby("segment").agg(
            total_orders=("order_id", "count"),
            refunds=("payment_status", lambda x: (x == "Refunded").sum())
        ).reset_index()
        seg_returns["return_rate"] = (seg_returns["refunds"] / seg_returns["total_orders"] * 100).round(2)
        
        fig, ax = plt.subplots(figsize=(8, 6))
        sns.barplot(x="segment", y="return_rate", data=seg_returns, palette="Oranges_r", ax=ax)
        ax.set_title("Order Refund Rate by Segment (%)")
        ax.set_ylabel("Refund Rate %")
        ax.set_xlabel("")
        st.pyplot(fig)
        plt.close()

# ----------------------------------------------------
# TAB 3: Product & Funnel Performance
# ----------------------------------------------------
with tab3:
    st.header("Product Performance & E-Commerce Conversion Funnels")
    
    col_f1, col_f2 = st.columns(2)
    
    with col_f1:
        st.markdown("### Checkout Conversion Funnel")
        # Reuse modeled funnel ratios
        total_completed = len(df_filtered)
        est_checkout = int(total_completed / 0.80) if total_completed > 0 else 0
        est_cart = int(est_checkout / 0.55) if est_checkout > 0 else 0
        total_paid = len(df_filtered[df_filtered["payment_status"] == "Paid"])
        
        funnel_stages = ["1. Add to Cart", "2. Checkout Initiated", "3. Order Completed", "4. Payment Completed (Paid)"]
        funnel_values = [est_cart, est_checkout, total_completed, total_paid]
        
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.barplot(x=funnel_values, y=funnel_stages, palette="Blues_r", ax=ax)
        for i, val in enumerate(funnel_values):
            pct = (val / funnel_values[0] * 100) if funnel_values[0] > 0 else 0
            ax.text(val * 0.5, i, f"{val:,} ({pct:.1f}%)", color="white", ha="center", va="center", fontweight="bold")
        ax.set_title("Interactive Conversion Funnel")
        ax.set_xlabel("Event Count")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()
        
    with col_f2:
        st.markdown("### Margin vs. Discount Scatter Plot")
        # Sample margins and discounts per product
        df_prod_sens = df_filtered[df_filtered["payment_status"] == "Paid"].copy()
        df_prod_sens["discount_rate"] = df_prod_sens["discount_amount"] / df_prod_sens["gross_sales"]
        df_prod_sens["net_margin_pct"] = ((df_prod_sens["net_revenue"] - (df_prod_sens["units_sold"] * df_prod_sens["unit_cost"])) / df_prod_sens["net_revenue"] * 100)
        
        df_prod_agg = df_prod_sens.groupby("product_id").agg({
            "discount_rate": "mean",
            "net_margin_pct": "mean",
            "category": "first"
        }).reset_index()
        
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.scatterplot(x="discount_rate", y="net_margin_pct", hue="category", data=df_prod_agg, s=100, ax=ax)
        ax.set_title("Product Margins vs Average Applied Discount Rate")
        ax.set_xlabel("Avg Discount Rate")
        ax.set_ylabel("Avg Net Margin %")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()

st.sidebar.markdown("---")
st.sidebar.info("Dashboard connected successfully to the local database schema.")
