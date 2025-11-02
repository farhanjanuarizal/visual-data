# app.py
"""
Shipment Analytics Dashboard - Streamlit
- Run: streamlit run app.py
- Requires: streamlit, pandas, numpy, plotly
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(page_title="Shipment Analytics Dashboard", layout="wide")

# --------------------------
# Helper: generate synthetic dataset
# --------------------------
@st.cache_data
def generate_sample_data(seed=42, n_customers=2000):
    np.random.seed(seed)
    # Date range (1 year)
    start = datetime(2023, 1, 1)
    dates = [start + timedelta(days=int(x)) for x in np.random.randint(0, 365, size=n_customers)]
    categories = ["Appliances", "Accessories", "Dishes", "Kitchen", "Food Materials", "Spices"]
    regions = ["California", "New York", "Illinois", "Missouri", "Alabama"]
    status_choices = ["Completed", "Refund", "Active"]
    amount = np.round(np.random.gamma(2.5, 50, size=n_customers), 2)
    delivery_days = np.clip(np.random.normal(5, 2, size=n_customers).astype(int), 1, 15)

    df = pd.DataFrame({
        "order_id": np.arange(1, n_customers + 1),
        "order_date": dates,
        "category": np.random.choice(categories, size=n_customers, p=[0.18,0.18,0.16,0.16,0.18,0.14]),
        "region": np.random.choice(regions, size=n_customers),
        "amount": amount,
        "delivery_days": delivery_days,
        "status": np.random.choice(status_choices, size=n_customers, p=[0.78, 0.05, 0.17])
    })

    # Build year-month for grouping
    df["year_month"] = df["order_date"].dt.to_period("M").astype(str)
    df["month"] = df["order_date"].dt.strftime("%b")
    df["year"] = df["order_date"].dt.year
    return df

# --------------------------
# Load data
# --------------------------
df = generate_sample_data()

# --------------------------
# Sidebar: filters
# --------------------------
st.sidebar.header("Filters")
min_date = df["order_date"].min()
max_date = df["order_date"].max()
date_range = st.sidebar.date_input("Date range", [min_date, max_date], min_value=min_date, max_value=max_date)
if len(date_range) != 2:
    st.sidebar.error("Pilih range tanggal (start & end).")

selected_cats = st.sidebar.multiselect("Product categories", options=sorted(df["category"].unique()), default=sorted(df["category"].unique()))
selected_regions = st.sidebar.multiselect("Regions", options=sorted(df["region"].unique()), default=sorted(df["region"].unique()))

# Apply filters
start_date, end_date = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
mask = (
    (df["order_date"] >= start_date) &
    (df["order_date"] <= end_date) &
    (df["category"].isin(selected_cats)) &
    (df["region"].isin(selected_regions))
)
filtered = df.loc[mask].copy()

# --------------------------
# Top: Title & KPIs
# --------------------------
st.title("Shipment Analytics Dashboard")
st.markdown(f"Showing: **{start_date.date()}** to **{end_date.date()}** — {len(filtered):,} records")

# KPI calculations
total_shipments = len(filtered)
completed = (filtered["status"] == "Completed").sum()
refunds = (filtered["status"] == "Refund").sum()
active = (filtered["status"] == "Active").sum()

kpi1, kpi2, kpi3, kpi4 = st.columns([2,2,2,2])
kpi1.metric("Total Shipments", f"{total_shipments:,}")
kpi2.metric("Completed", f"{completed:,}", f"{round(completed/total_shipments*100,1) if total_shipments>0 else 0}% of total")
kpi3.metric("Refund", f"{refunds:,}", f"{round(refunds/total_shipments*100,1) if total_shipments>0 else 0}% of total")
kpi4.metric("Active Shipments", f"{active:,}", f"{round(active/total_shipments*100,1) if total_shipments>0 else 0}% of total")

st.markdown("---")

# --------------------------
# Layout: Charts area
# --------------------------
left_col, right_col = st.columns((2,2))

# Monthly shipments: stacked bar by status
with left_col:
    st.subheader("Monthly Shipments")
    grp = filtered.groupby(["year_month", "status"]).size().reset_index(name="count")
    # ensure chronological order
    grp["year_month_dt"] = pd.to_datetime(grp["year_month"] + "-01")
    grp = grp.sort_values("year_month_dt")
    fig_bar = px.bar(
        grp,
        x="year_month_dt",
        y="count",
        color="status",
        labels={"year_month_dt":"Month", "count":"Shipments"},
        title="Shipments per Month by Status",
        barmode="stack"
    )
    fig_bar.update_layout(xaxis=dict(tickformat="%b %Y"))
    st.plotly_chart(fig_bar, use_container_width=True)

# Sales trend line
with right_col:
    st.subheader("Sales Trend")
    sales = filtered.groupby("order_date").agg({"amount":"sum"}).reset_index()
    sales = sales.sort_values("order_date")
    fig_line = px.line(sales, x="order_date", y="amount", labels={"order_date":"Date", "amount":"Sales"}, title="Daily Sales Trend")
    st.plotly_chart(fig_line, use_container_width=True)

st.markdown("---")

# Lower row: donut + avg check + delivery time
c1, c2, c3 = st.columns((1.2,1,1))

with c1:
    st.subheader("Popular Categories")
    cat = filtered.groupby("category").size().reset_index(name="count")
    if cat["count"].sum() == 0:
        st.info("No data for selected filters.")
    else:
        fig_pie = px.pie(cat, names="category", values="count", hole=0.45, title="Orders by Category")
        st.plotly_chart(fig_pie, use_container_width=True)

with c2:
    st.subheader("Average Check")
    avg_check = filtered.groupby("category").agg(avg_amount=("amount","mean")).reset_index().sort_values("avg_amount", ascending=False)
    fig_avg = px.bar(avg_check, x="avg_amount", y="category", orientation="h", labels={"avg_amount":"Avg Amount", "category":"Category"}, title="Avg Check per Category")
    st.plotly_chart(fig_avg, use_container_width=True)

with c3:
    st.subheader("Avg Delivery Time by Region")
    dt = filtered.groupby("region").agg(avg_delivery=("delivery_days","mean")).reset_index().sort_values("avg_delivery", ascending=False)
    fig_dt = px.bar(dt, x="avg_delivery", y="region", orientation="h", labels={"avg_delivery":"Avg Delivery (days)", "region":"Region"}, title="Average Delivery Days")
    st.plotly_chart(fig_dt, use_container_width=True)

st.markdown("---")

# --------------------------
# Table & export
# --------------------------
st.subheader("Data Table (sample)")
st.dataframe(filtered.sort_values("order_date").reset_index(drop=True).head(200))

# download CSV
csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button(label="Download filtered data as CSV", data=csv, file_name="shipment_filtered.csv", mime="text/csv")

# footer / notes
st.caption("This is a demo dataset. Replace `generate_sample_data()` with real data-loading function (pd.read_csv or database query) for production.")
