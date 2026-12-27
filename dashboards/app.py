import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

PROJECT_DIR = Path(__file__).resolve().parent.parent

# LOAD DATA
@st.cache_data
def load_data():

    orders = pd.read_csv(
        PROJECT_DIR /
        "data/cleaned/orders_with_economics.csv"
    )

    assignment = pd.read_csv(
        PROJECT_DIR /
        "data/raw/cleaned/experiment_assignment.csv"
    )

    orders = orders.merge(
        assignment[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    orders["on_time"] = (
        orders["delivered_minutes"] <=
        orders["promised_minutes"]
    )

    return orders

df = load_data()

# TITLE
st.title("🌙 Zippto Night Owl")
st.caption(
    "Midnight Delivery Intelligence | "
    "28 September – 22 November 2026"
)

# SIDEBAR FILTERS
st.sidebar.header("Dashboard Filters")

cities = st.sidebar.multiselect(
    "City",
    sorted(df["city"].unique()),
    default=sorted(df["city"].unique())
)

bands = st.sidebar.multiselect(
    "Hour Band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

weeks = st.sidebar.multiselect(
    "Launch Week",
    sorted(df["week"].unique()),
    default=sorted(df["week"].unique())
)

groups = st.sidebar.multiselect(
    "Experiment Group",
    sorted(df["experiment_group"].dropna().unique()),
    default=sorted(
        df["experiment_group"].dropna().unique()
    )
)

hours = st.sidebar.slider(
    "Hour of Day",
    0, 23, (0, 23)
)

# APPLY FILTERS
filtered = df[
    (df["city"].isin(cities)) &
    (df["hour_band"].isin(bands)) &
    (df["week"].isin(weeks)) &
    (df["experiment_group"].isin(groups)) &
    (df["order_hour"].between(hours[0], hours[1]))
].copy()

# STORE-LEVEL DRILL-DOWN
store_options = [
    "All Stores"
] + sorted(filtered["store_id"].unique().tolist())

selected_store = st.sidebar.selectbox(
    "Store Drill-down",
    store_options
)

if selected_store != "All Stores":
    filtered = filtered[
        filtered["store_id"] == selected_store
    ]

if filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

# KPI CALCULATIONS
total_orders = len(filtered)
net_gmv = filtered["net_gmv"].sum()
aov = filtered["gmv"].mean()

margin = filtered["contribution_margin"].mean()

customer_counts = (
    filtered.groupby("customer_id").size()
)

repeat_rate = (
    customer_counts.ge(2).mean() * 100
)

on_time = filtered["on_time"].mean() * 100

# KPI CARDS
col1, col2, col3 = st.columns(3)

col1.metric("Total Orders", f"{total_orders:,}")
col2.metric("Net GMV", f"₹{net_gmv:,.0f}")
col3.metric("Average Order Value", f"₹{aov:,.2f}")

col4, col5, col6 = st.columns(3)

col4.metric("Margin per Order", f"₹{margin:,.2f}")
col5.metric("Repeat Rate", f"{repeat_rate:.2f}%")
col6.metric("On-Time Delivery", f"{on_time:.2f}%")

st.caption(
    "Repeat rate is recalculated within the selected "
    "filters. Store costs retain their original allocation."
)

# DASHBOARD TABS
tab1, tab2, tab3, tab4 = st.tabs([
    "Executive Overview",
    "Unit Economics",
    "Experiment Analysis",
    "Store Drill-down"
])

# TAB 1: EXECUTIVE OVERVIEW
with tab1:

    left, right = st.columns(2)

    city_margin = (
        filtered.groupby(["city", "hour_band"])
        ["contribution_margin"]
        .mean()
        .reset_index()
    )

    fig = px.bar(
        city_margin,
        x="city",
        y="contribution_margin",
        color="hour_band",
        barmode="group",
        title="Contribution Margin by City",
        color_discrete_map={
            "Day": "#10b981",
            "Night": "#ef4444"
        }
    )

    left.plotly_chart(fig, use_container_width=True)

    weekly = (
        filtered.groupby(["week", "hour_band"])
        .size()
        .reset_index(name="orders")
    )

    fig = px.line(
        weekly,
        x="week",
        y="orders",
        color="hour_band",
        markers=True,
        title="Weekly Order Demand"
    )

    right.plotly_chart(fig, use_container_width=True)

    hourly = (
        filtered.groupby("order_hour")
        .size()
        .reset_index(name="orders")
    )

    fig = px.bar(
        hourly,
        x="order_hour",
        y="orders",
        title="Demand by Hour of Day"
    )

    st.plotly_chart(fig, use_container_width=True)

# TAB 2: UNIT ECONOMICS
with tab2:

    st.subheader("Revenue-to-Contribution Waterfall")

    fig = go.Figure(go.Waterfall(
        measure=[
            "absolute",
            "relative",
            "relative",
            "relative",
            "total"
        ],
        x=[
            "Net Revenue",
            "Rider Cost",
            "Packaging",
            "Store Cost",
            "Contribution"
        ],
        y=[
            filtered["net_revenue"].mean(),
            -filtered["rider_cost"].mean(),
            -filtered["packaging_cost"].mean(),
            -filtered["store_cost"].mean(),
            0
        ],
        textposition="outside",
        texttemplate="%{y:.2f}",
        decreasing={
            "marker": {"color": "#ef4444"}
        },
        increasing={
            "marker": {"color": "#10b981"}
        }
    ))

    fig.update_layout(
        yaxis_title="INR per Order"
    )

    st.plotly_chart(fig, use_container_width=True)

    heatmap = filtered.pivot_table(
        index="city",
        columns="order_hour",
        values="contribution_margin",
        aggfunc="mean"
    )

    fig = px.imshow(
        heatmap,
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        aspect="auto",
        title="City × Hour Profitability Heatmap"
    )

    st.plotly_chart(fig, use_container_width=True)

    city_summary = (
        filtered.groupby("city")
        .agg(
            orders=("order_id", "count"),
            net_gmv=("net_gmv", "sum"),
            total_margin=("contribution_margin", "sum"),
            margin_per_order=("contribution_margin", "mean")
        ).round(2)
    )

    st.dataframe(city_summary, use_container_width=True)

# TAB 3: EXPERIMENT ANALYSIS
with tab3:

    st.info(
        "Experiment results use the full assigned population, "
        "including zero-order users. These results are not "
        "affected by the sidebar filters."
    )

    experiment_results = pd.read_csv(
        PROJECT_DIR /
        "reports/experiment_results.csv"
    )

    weekly_experiment = pd.read_csv(
        PROJECT_DIR /
        "reports/weekly_experiment.csv"
    )

    fig = px.line(
        weekly_experiment,
        x="week",
        y=["free_delivery", "control"],
        markers=True,
        title="Weekly Orders per Assigned User"
    )

    st.plotly_chart(fig, use_container_width=True)

    fig = px.line(
        weekly_experiment,
        x="week",
        y="lift_pct",
        markers=True,
        title="Novelty Effect: Weekly Treatment Lift"
    )

    fig.add_hline(
        y=0, line_dash="dash"
    )

    st.plotly_chart(fig, use_container_width=True)

    weekly_experiment["upper_error"] = (
        weekly_experiment["ci_upper"] -
        weekly_experiment["effect"]
    )

    weekly_experiment["lower_error"] = (
        weekly_experiment["effect"] -
        weekly_experiment["ci_lower"]
    )

    fig = px.scatter(
        weekly_experiment,
        x="week",
        y="effect",
        error_y="upper_error",
        error_y_minus="lower_error",
        title="Weekly Treatment Effect and 95% CI"
    )

    fig.add_hline(y=0, line_dash="dash")

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        experiment_results.round(6),
        use_container_width=True,
        hide_index=True
    )

# TAB 4: STORE DRILL-DOWN
with tab4:

    st.subheader("Store Performance and Operational Metrics")

    store_summary = (
        filtered.groupby(["city", "store_id"])
        .agg(
            orders=("order_id", "count"),
            gross_gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            total_margin=("contribution_margin", "sum"),
            margin_per_order=("contribution_margin", "mean"),
            on_time_rate=("on_time", "mean")
        )
        .reset_index()
    )

    store_summary["refund_rate_pct"] = (
        100 * store_summary["refund_amount"] /
        store_summary["gross_gmv"]
    )

    store_summary["on_time_rate"] *= 100

    store_summary = store_summary.round(2)

    st.dataframe(
        store_summary,
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        store_summary.sort_values("margin_per_order"),
        x="store_id",
        y="margin_per_order",
        color="city",
        title="Store-Level Contribution Margin"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.download_button(
        label="Download Filtered Store Report",
        data=store_summary.to_csv(index=False),
        file_name="store_performance.csv",
        mime="text/csv"
    )