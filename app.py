from pathlib import Path

import pandas as pd
import streamlit as st

st.title("Thales Manufacturing Dashboard")

csv_path = Path(__file__).with_name("Thales_Group_Manufacturing.csv")
df = pd.read_csv(csv_path)

df["Recorded_At"] = pd.to_datetime(
    df["Date"] + " " + df["Timestamp"],
    format="%d-%m-%Y %H:%M:%S"
)
df["Recorded_Date"] = df["Recorded_At"].dt.date

machine_ids = sorted(df["Machine_ID"].unique().tolist())
selected_machine = st.sidebar.selectbox("Machine", ["All machines", *machine_ids])

modes = sorted(df["Operation_Mode"].unique().tolist())
selected_mode = st.sidebar.selectbox("Operating mode", ["All modes", *modes])

first_date = df["Recorded_Date"].min()
last_date = df["Recorded_Date"].max()
selected_dates = st.sidebar.date_input(
    "Date range",
    value=(first_date, last_date),
    min_value=first_date,
    max_value=last_date
)

filtered_df = df
if selected_machine != "All machines":
    filtered_df = filtered_df[filtered_df["Machine_ID"] == selected_machine]

if selected_mode != "All modes":
    filtered_df = filtered_df[filtered_df["Operation_Mode"] == selected_mode]

if len(selected_dates) != 2:
    st.info("Select a start and end date.")
    st.stop()

start_date, end_date = selected_dates
filtered_df = filtered_df[
    filtered_df["Recorded_Date"].between(start_date, end_date)
]

st.metric("Readings", f"{len(filtered_df):,}")

if filtered_df.empty:
    st.info("No readings match the selected filters.")
    st.stop()

st.header("Network Performance Overview")

latency_score = 100 * (50 - filtered_df["Network_Latency_ms"]) / 49
packet_loss_score = 100 * (5 - filtered_df["Packet_Loss_%"]) / 5
stability_index = ((latency_score + packet_loss_score) / 2).mean()

st.metric("Network Stability Index", f"{stability_index:.2f} / 100")

import plotly.express as px

daily_network = filtered_df.groupby("Recorded_Date", as_index=False)[
    ["Network_Latency_ms", "Packet_Loss_%"]
].mean()

latency_chart = px.line(
    daily_network,
    x="Recorded_Date",
    y="Network_Latency_ms",
    markers=True,
    title="Daily Average Network Latency",
    labels={"Recorded_Date": "Date", "Network_Latency_ms": "Latency (ms)"}
)
st.plotly_chart(latency_chart)

packet_loss_chart = px.line(
    daily_network,
    x="Recorded_Date",
    y="Packet_Loss_%",
    markers=True,
    title="Daily Average Packet Loss",
    labels={"Recorded_Date": "Date", "Packet_Loss_%": "Packet loss (%)"}
)
st.plotly_chart(packet_loss_chart)

st.header("Network vs Efficiency")

all_scores = (
    100 * (50 - df["Network_Latency_ms"]) / 49
    + 100 * (5 - df["Packet_Loss_%"]) / 5
) / 2

network_quality = pd.qcut(
    all_scores, q=3, labels=["Low", "Medium", "High"]
).rename("Network_Quality")

efficiency_mix = pd.crosstab(
    network_quality.loc[filtered_df.index],
    filtered_df["Efficiency_Status"],
    normalize="index"
).mul(100)

efficiency_chart = px.bar(
    efficiency_mix,
    title="Efficiency Distribution by Network Quality",
    labels={
        "Network_Quality": "Network quality",
        "value": "Share of readings (%)",
        "Efficiency_Status": "Efficiency status"
    }
)
st.plotly_chart(efficiency_chart)

speed_chart = px.scatter(
    filtered_df,
    x="Network_Latency_ms",
    y="Production_Speed_units_per_hr",
    color="Efficiency_Status",
    hover_data=["Machine_ID", "Operation_Mode"],
    title="Network Latency vs Production Speed",
    labels={
        "Network_Latency_ms": "Network latency (ms)",
        "Production_Speed_units_per_hr": "Production speed (units/hour)",
        "Efficiency_Status": "Efficiency status"
    },
    render_mode="webgl"
)
st.plotly_chart(speed_chart)

st.header("Quality & Error Impact")

error_chart = px.scatter(
    filtered_df,
    x="Packet_Loss_%",
    y="Error_Rate_%",
    color="Operation_Mode",
    hover_data=["Machine_ID"],
    title="Operational Error Rate vs Packet Loss",
    labels={
        "Packet_Loss_%": "Packet loss (%)",
        "Error_Rate_%": "Operational error rate (%)",
        "Operation_Mode": "Operating mode"
    },
    render_mode="webgl"
)
st.plotly_chart(error_chart)

quality_readings = filtered_df.assign(
    Packet_Loss_Band=pd.cut(
        filtered_df["Packet_Loss_%"],
        bins=[0, 1, 2, 3, 4, 5],
        labels=["0–1%", ">1–2%", ">2–3%", ">3–4%", ">4–5%"],
        include_lowest=True
    )
)

defect_summary = (
    quality_readings.groupby("Packet_Loss_Band", observed=True, as_index=False)
    ["Quality_Control_Defect_Rate_%"]
    .agg(Average_Defect_Rate="mean", Readings="size")
)

defect_chart = px.bar(
    defect_summary,
    x="Packet_Loss_Band",
    y="Average_Defect_Rate",
    hover_data=["Readings"],
    title="Average Recorded Defect Rate by Packet Loss",
    labels={
        "Packet_Loss_Band": "Packet-loss range",
        "Average_Defect_Rate": "Average recorded defect rate (%)"
    }
)
st.plotly_chart(defect_chart)

st.header("6G Optimization Insights")
st.subheader("Latency threshold check")

latency_labels = ["0–10", ">10–20", ">20–30", ">30–40", ">40–50"]
latency_readings = filtered_df.assign(
    Latency_Band=pd.cut(
        filtered_df["Network_Latency_ms"],
        bins=[0, 10, 20, 30, 40, 50],
        labels=latency_labels
    ),
    Low_Efficiency=filtered_df["Efficiency_Status"].eq("Low") * 100
)

latency_check = latency_readings.groupby("Latency_Band", observed=True).agg(
    readings=("Low_Efficiency", "size"),
    low_efficiency_pct=("Low_Efficiency", "mean")
)

st.dataframe(latency_check.round(2).rename(columns={
    "readings": "Readings",
    "low_efficiency_pct": "Low efficiency (%)"
}))

baseline = "0–10"
higher_bands = latency_check.drop(index=baseline, errors="ignore")
eligible_bands = higher_bands[higher_bands["readings"] >= 30]

st.caption(
    "Flags an increase of at least 2 percentage points above the 0–10 ms band. "
    "Each compared band needs at least 30 readings."
)

if (
    baseline not in latency_check.index
    or latency_check.loc[baseline, "readings"] < 30
    or eligible_bands.empty
):
    st.info("Too few readings in the selected bands to check for a threshold.")
else:
    increase = (
        eligible_bands["low_efficiency_pct"]
        - latency_check.loc[baseline, "low_efficiency_pct"]
    )
    flagged_bands = increase[increase >= 2]

    if flagged_bands.empty:
        st.info("No latency band met the threshold rule in this selection.")
    else:
        bands = ", ".join(flagged_bands.index)
        st.info(f"Candidate latency bands for investigation: {bands} ms.")

st.subheader("Packet-loss risk zones")

loss_check = quality_readings.groupby("Packet_Loss_Band", observed=True).agg(
    readings=("Error_Rate_%", "size"),
    error_rate=("Error_Rate_%", "mean"),
    defect_rate=("Quality_Control_Defect_Rate_%", "mean")
)

st.dataframe(loss_check.round(2).rename(columns={
    "readings": "Readings",
    "error_rate": "Average error rate (%)",
    "defect_rate": "Average recorded defect rate (%)"
}))

loss_baseline = "0–1%"
higher_loss = loss_check.drop(index=loss_baseline, errors="ignore")
eligible_loss = higher_loss[higher_loss["readings"] >= 30]
outcomes = ["error_rate", "defect_rate"]

st.caption(
    "Flags an increase of at least 2 percentage points in errors or defects "
    "above the 0–1% packet-loss band. Each compared band needs at least 30 readings."
)

if (
    loss_baseline not in loss_check.index
    or loss_check.loc[loss_baseline, "readings"] < 30
    or eligible_loss.empty
):
    st.info("Too few readings in the selected bands to check for a risk zone.")
else:
    loss_increase = eligible_loss[outcomes].sub(loss_check.loc[loss_baseline, outcomes])
    flagged_loss = loss_increase[(loss_increase >= 2).any(axis=1)]

    if flagged_loss.empty:
        st.info("No packet-loss band met the risk rule in this selection.")
    else:
        bands = ", ".join(flagged_loss.index)
        st.info(f"Candidate packet-loss risk zones: {bands}.")
