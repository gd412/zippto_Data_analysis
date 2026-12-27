import pandas as pd
import streamlit as st
import re


def answer_question(question, df, project_dir):

    q = question.lower().strip()

    # Experiment lift uses all assigned users
    if "lift" in q or "experiment result" in q:

        results = pd.read_csv(
            project_dir / "reports/experiment_results.csv"
        )

        row = results[
            results["metric"] == "night_orders"
        ].iloc[0]

        lift = (
            row["free_delivery"] /
            row["control"] - 1
        ) * 100

        return (
            f"Free delivery increased night orders per "
            f"assigned user by **{lift:.2f}%**.\n\n"
            f"- Free delivery: {row['free_delivery']:.4f}\n"
            f"- Control: {row['control']:.4f}\n"
            f"- p-value: {row['p_value']:.3g}\n\n"
            "Source: Full assigned-user experiment analysis."
        )

    # Forecast questions
    if "forecast" in q or "prediction" in q:

        forecast = pd.read_csv(
            project_dir /
            "reports/night_demand_forecast.csv"
        )

        total = forecast["Forecast"].sum()

        return (
            f"Predicted night demand for the next four "
            f"weeks is **{total:,.0f} orders**.\n\n"
            f"Average weekly forecast: "
            f"{forecast['Forecast'].mean():,.0f} orders.\n\n"
            "Assumption: Existing policies and operations continue."
        )

    # Create analytical subset
    data = df.copy()

    selected_cities = []

    for city in df["city"].unique():

        if city.lower() in q:
            selected_cities.append(city)

    if selected_cities:

        data = data[
            data["city"].isin(selected_cities)
        ]

    # Hour band filter
    if "night" in q and "day" not in q:

        data = data[data["hour_band"] == "Night"]

    elif "day" in q and "night" not in q:

        data = data[data["hour_band"] == "Day"]

    # Week filter
    week_match = re.search(r"week\s*(\d+)", q)

    if week_match:

        week = int(week_match.group(1))

        data = data[data["week"] == week]

    # Experiment group filter
    if "free delivery" in q and "control" not in q:

        data = data[
            data["experiment_group"] == "free_delivery"
        ]

    elif "control" in q and "free delivery" not in q:

        data = data[
            data["experiment_group"] == "control"
        ]

    if data.empty:
        return "No orders match the requested filters."

    # City ranking
    if any(word in q for word in [
        "worst", "most negative", "least profitable",
        "best margin", "most profitable"
    ]):

        ranking = (
            data.groupby("city")
            ["contribution_margin"].mean()
        )

        if any(word in q for word in [
            "worst", "negative", "least profitable"
        ]):

            city = ranking.idxmin()

        else:

            city = ranking.idxmax()

        return (
            f"**{city}** has an average contribution "
            f"margin of **₹{ranking[city]:,.2f} per order** "
            "within the requested selection."
        )

    # Refund rate
    elif "refund" in q:

        rate = (
            data["refund_amount"].sum() /
            data["gmv"].sum()
        ) * 100

        return f"Refunded GMV rate: **{rate:.2f}%**."

    # Average order value
    elif "aov" in q or "average order value" in q:

        return (
            f"Average order value: "
            f"**₹{data['gmv'].mean():,.2f}**."
        )

    # Service performance
    elif "on-time" in q or "on time" in q:

        rate = (
            data["delivered_minutes"] <=
            data["promised_minutes"]
        ).mean() * 100

        return f"On-time delivery rate: **{rate:.2f}%**."

    # Repeat customer behaviour
    elif "repeat" in q:

        counts = data.groupby("customer_id").size()

        rate = counts.ge(2).mean() * 100

        return (
            f"Repeat customer rate: **{rate:.2f}%** "
            "within the requested selection."
        )

    # Contribution margin
    elif "margin" in q or "profit" in q or "loss" in q:

        total_margin = data["contribution_margin"].sum()
        margin_per_order = data["contribution_margin"].mean()

        return (
            f"- Total contribution: "
            f"**₹{total_margin:,.2f}**\n"
            f"- Contribution per order: "
            f"**₹{margin_per_order:,.2f}**\n"
            f"- Delivered orders: **{len(data):,}**"
        )

    # GMV
    elif "gmv" in q or "sales" in q:

        return (
            f"- Gross GMV: ₹{data['gmv'].sum():,.2f}\n"
            f"- Net GMV: ₹{data['net_gmv'].sum():,.2f}"
        )

    # Order volume
    elif "orders" in q or "demand" in q:

        return (
            f"Total delivered orders matching the "
            f"requested filters: **{len(data):,}**."
        )

    else:

        return (
            "I currently support questions about orders, GMV, "
            "AOV, contribution margin, refund rate, repeat rate, "
            "on-time delivery, experiment lift and demand forecasting."
        )


def render_chatbot(df, project_dir):

    st.subheader("🤖 Ask Zippto's Data")

    st.caption(
        "Answers are calculated from cleaned post-launch data. "
        "Specify city, week, hour band or experiment group "
        "in your question. The chatbot uses its own filters."
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    with st.expander("Example Questions"):

        st.markdown("""
        - Which city has the worst night margin?
        - What is the night AOV in Bengaluru?
        - How many night orders were placed in week 2?
        - What is the night refund rate in Mumbai?
        - What was the free delivery lift?
        - What is the four-week demand forecast?
        - What is the night repeat rate?
        """)

    if st.button("Clear Chat"):

        st.session_state.chat_history = []
        st.rerun()

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "Ask a business question about Zippto..."
    )

    if question:

        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        response = answer_question(
            question, df, project_dir
        )

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response
        })

        with st.chat_message("assistant"):
            st.markdown(response)