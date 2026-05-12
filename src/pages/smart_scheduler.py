"""
Page 3: Smart Shift Appliance Scheduler
Finds the cheapest + safest 2-hour window in the next 24 hours for any heavy appliance.
Uses REAL KSEB Time-of-Use tariff structure + predicted load from XGBoost.
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import datetime
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES, get_live_weather
from src.prediction import predict_next_24h
from src.scoring_engine import calculate_grid_health_score, get_risk_status

# ── KSEB Time-of-Use Tariff (₹/kWh) ──
def get_tariff(hour):
    """Real KSEB ToU approximate domestic tariff."""
    if 18 <= hour <= 22:
        return 7.20  # Peak
    elif 6 <= hour < 18:
        return 6.00  # Normal
    else:
        return 5.40  # Off-peak

# ── Appliance Database (real wattages) ──
APPLIANCES = {
    "Washing Machine": {"watt": 500, "duration_hrs": 1.5, "icon": "🫧"},
    "Water Heater (Geyser)": {"watt": 2000, "duration_hrs": 0.5, "icon": "🚿"},
    "Iron Box": {"watt": 1000, "duration_hrs": 0.5, "icon": "👔"},
    "AC (1.5 ton)": {"watt": 1500, "duration_hrs": 2.0, "icon": "❄️"},
    "Water Motor Pump": {"watt": 1500, "duration_hrs": 1.0, "icon": "💧"},
    "EV Charger": {"watt": 3300, "duration_hrs": 3.0, "icon": "🔌"},
    "Induction Cooker": {"watt": 1800, "duration_hrs": 0.75, "icon": "🍳"},
    "Microwave Oven": {"watt": 1200, "duration_hrs": 0.25, "icon": "📡"},
}


def render(lang, t, district, df):
    st.title("⏰ Smart Shift Appliance Scheduler")
    st.markdown(f"**Find the cheapest & safest time to run heavy appliances in {district}.**")

    df_dist = df[df['district'] == district].sort_values('timestamp').reset_index(drop=True)
    now = datetime.datetime.now()
    today = datetime.date.today()
    base_cap = DISTRICT_CAPACITIES[district]

    # Get today's data
    df_day = df_dist[df_dist['timestamp'].dt.date == today].copy()
    if len(df_day) < 24:
        # Fallback to the last full day in data
        last_date = df_dist['timestamp'].dt.date.unique()[-2]
        df_day = df_dist[df_dist['timestamp'].dt.date == last_date].copy()

    current_hour = now.hour
    try:
        current_row = df_day[df_day['hour'] == current_hour].iloc[0]
        current_idx = current_row.name
    except (IndexError, KeyError):
        current_idx = df_day.index[0]

    # Predict next 24 hours
    next_24 = df_dist.iloc[current_idx:current_idx + 24].copy()
    preds = predict_next_24h(district, next_24)
    if preds is None:
        st.error("Model not trained. Run `python src/train_model.py` first.")
        return
    next_24['predicted_load'] = preds

    # ── Appliance Selector ──
    st.markdown("---")
    col_sel, col_info = st.columns([2, 1])

    with col_sel:
        appliance_name = st.selectbox("Select Appliance", list(APPLIANCES.keys()))
    app = APPLIANCES[appliance_name]

    with col_info:
        st.markdown(f"""
        <div class="glass-card">
            <span style="font-size:36px;">{app['icon']}</span>
            <h4 style="margin:4px 0;">{appliance_name}</h4>
            <p style="color:#c2c6d6; margin:0;">Power: <strong>{app['watt']}W</strong> · Duration: <strong>{app['duration_hrs']}h</strong></p>
        </div>
        """, unsafe_allow_html=True)

    # ── Calculate cost & risk for every hour slot ──
    slots = []
    for _, row in next_24.iterrows():
        h = int(row['hour'])
        tariff = get_tariff(h)
        energy_kwh = (app['watt'] / 1000) * app['duration_hrs']
        cost = round(tariff * energy_kwh, 2)

        score = calculate_grid_health_score(row['predicted_load'], row['rainfall'], row['wind_speed'], row['temperature'], base_cap)
        status = get_risk_status(score)
        load_pct = int((row['predicted_load'] / base_cap) * 100)

        slots.append({
            'Hour': h,
            'Time': row['timestamp'].strftime('%I:%M %p') if pd.notnull(row['timestamp']) else f"{h:02d}:00",
            'Timestamp': row['timestamp'],
            'Tariff': tariff,
            'Cost (₹)': cost,
            'Grid Score': score,
            'Status': status,
            'Load %': load_pct,
            'Predicted Load': row['predicted_load']
        })

    slots_df = pd.DataFrame(slots)

    # ── Find the optimal window ──
    # Optimal = lowest cost where grid is Stable or Moderate
    safe_slots = slots_df[slots_df['Status'].isin(['Stable', 'Moderate'])]
    if len(safe_slots) > 0:
        best = safe_slots.loc[safe_slots['Cost (₹)'].idxmin()]
    else:
        best = slots_df.loc[slots_df['Cost (₹)'].idxmin()]

    current_slot = slots_df.iloc[0] if len(slots_df) > 0 else best
    savings = round(current_slot['Cost (₹)'] - best['Cost (₹)'], 2)

    # ── Results ──
    st.markdown("---")
    col_r1, col_r2, col_r3 = st.columns(3)
    with col_r1:
        st.metric("🕐 Best Time", best['Time'])
    with col_r2:
        st.metric("💰 Cost at Best Time", f"₹{best['Cost (₹)']}")
    with col_r3:
        st.metric("💸 You Save", f"₹{max(0, savings)}", f"vs running now (₹{current_slot['Cost (₹)']})")

    if best['Status'] in ['Stable', 'Moderate']:
        st.markdown(f'<div class="advice-safe">✅ <strong>RECOMMENDED:</strong> Run your <strong>{appliance_name}</strong> at <strong>{best["Time"]}</strong> — the grid is <strong>{best["Status"]}</strong> and the electricity rate is at its lowest (₹{best["Tariff"]}/unit).</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="advice-error">⚠️ <strong>WARNING:</strong> No fully safe window found in the next 24h. The least risky time is <strong>{best["Time"]}</strong>.</div>', unsafe_allow_html=True)

    # ── Timeline Visualization ──
    st.markdown("---")
    st.subheader("📈 24-Hour Cost & Grid Risk Timeline")

    fig = go.Figure()

    # Cost bars
    fig.add_trace(go.Bar(
        x=slots_df['Time'],
        y=slots_df['Cost (₹)'],
        name='Cost (₹)',
        marker_color=[
            '#10B981' if s == 'Stable' else '#F59E0B' if s == 'Moderate' else '#EF4444' if s == 'Risky' else '#991B1B'
            for s in slots_df['Status']
        ],
        opacity=0.8,
        hovertemplate="Time: %{x}<br>Cost: ₹%{y}<br>Status: %{customdata}<extra></extra>",
        customdata=slots_df['Status']
    ))

    # Highlight best slot
    best_idx = slots_df[slots_df['Time'] == best['Time']].index[0]
    fig.add_trace(go.Scatter(
        x=[best['Time']],
        y=[best['Cost (₹)'] + 0.5],
        mode='markers+text',
        marker=dict(size=18, color='#adc6ff', symbol='star'),
        text=["⭐ BEST"],
        textposition='top center',
        textfont=dict(size=14, color='#adc6ff'),
        name='Optimal Slot',
        showlegend=True
    ))

    fig.update_layout(
        template="plotly_dark",
        margin=dict(l=10, r=10, t=30, b=10),
        xaxis=dict(tickangle=-45),
        yaxis=dict(title="Cost (₹)"),
        height=400,
        paper_bgcolor='#0b1326',
        plot_bgcolor='rgba(11,19,38,0.5)',
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Detailed Table ──
    with st.expander("📋 View Full 24-Hour Schedule"):
        def color_status(val):
            c = {"Stable": "color: #10B981", "Moderate": "color: #F59E0B", "Risky": "color: #EF4444", "Critical": "color: #991B1B"}
            return c.get(val, "")
        display_cols = ['Time', 'Tariff', 'Cost (₹)', 'Grid Score', 'Status', 'Load %']
        styled = slots_df[display_cols].style.map(color_status, subset=['Status'])
        st.dataframe(styled, use_container_width=True, height=400)
