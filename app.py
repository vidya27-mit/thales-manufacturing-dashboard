scatter_readings = filtered_df
scatter_note = ""
if len(filtered_df) > 5_000:
    scatter_readings = filtered_df.sample(n=5_000, random_state=42)
    scatter_note = " (sample of 5,000 readings)"

speed_chart = px.scatter(
    scatter_readings,
    x="Network_Latency_ms",
    y="Production_Speed_units_per_hr",
    color="Efficiency_Status",
    hover_data=["Machine_ID", "Operation_Mode"],
    title=f"Network Latency vs Production Speed{scatter_note}",
    labels={
        "Network_Latency_ms": "Network latency (ms)",
        "Production_Speed_units_per_hr": "Production speed (units/hour)",
        "Efficiency_Status": "Efficiency status"
    },
    render_mode="svg"
)
st.plotly_chart(speed_chart)

st.header("Quality & Error Impact")

error_chart = px.scatter(
    scatter_readings,
    x="Packet_Loss_%",
    y="Error_Rate_%",
    color="Operation_Mode",
    hover_data=["Machine_ID"],
    title=f"Operational Error Rate vs Packet Loss{scatter_note}",
    labels={
        "Packet_Loss_%": "Packet loss (%)",
        "Error_Rate_%": "Operational error rate (%)",
        "Operation_Mode": "Operating mode"
    },
    render_mode="svg"
)
st.plotly_chart(error_chart)
