"""
Page 1: Dashboard — the original grid health overview.
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import datetime
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES, get_live_weather
from src.prediction import predict_next_24h, get_shap_values
from src.scoring_engine import calculate_grid_health_score, get_risk_status
from src.recommendations import generate_recommendations, calculate_savings


def render(lang, t, district, df):
    st.title(t["title"])
    st.markdown(f"**{t['subtitle']}**")

    now = datetime.datetime.now()
    df_dist = df[df['district'] == district].sort_values(by='timestamp').reset_index(drop=True)

    today = datetime.date.today()
    demo_dates = df_dist['timestamp'].dt.date.unique()
    demo_dates = demo_dates[1:-1]

    selected_date = st.date_input(t["date"], value=today, label_visibility="collapsed")

    df_day = df_dist[df_dist['timestamp'].dt.date == selected_date].copy()
    if len(df_day) < 24:
        st.warning("Selected date doesn't have 24 hours of data. Try another date.")
        return

    current_hour = now.hour
    try:
        current_row = df_day[df_day['hour'] == current_hour].iloc[0]
        current_idx = current_row.name
    except IndexError:
        current_idx = df_day.index[12]
        current_row = df_dist.iloc[current_idx]

    next_24_df = df_dist.iloc[current_idx:current_idx + 24].copy()
    preds = predict_next_24h(district, next_24_df)

    if preds is None:
        st.error("Models not trained yet. Run `python src/train_model.py` first.")
        return

    next_24_df['predicted_load'] = preds

    base_cap = DISTRICT_CAPACITIES[district]
    curr_load = current_row['load_mw']

    live_weather = get_live_weather(district)
    if live_weather:
        curr_rain = live_weather['rainfall']
        curr_wind = live_weather['wind_speed']
        curr_temp = live_weather['temperature']
    else:
        curr_rain = current_row['rainfall']
        curr_wind = current_row['wind_speed']
        curr_temp = current_row['temperature']

    score = calculate_grid_health_score(curr_load, curr_rain, curr_wind, curr_temp, base_cap)
    status = get_risk_status(score)

    color_map = {"Stable": "#00CC96", "Moderate": "#FFA15A", "Risky": "#EF553B", "Critical": "#B22222"}
    status_color = color_map.get(status, "white")

    # ── Future analysis ──
    return_to_normal_time = None
    high_load_time = None
    for i, row in next_24_df.iloc[1:13].iterrows():
        f_score = calculate_grid_health_score(row['predicted_load'], row['rainfall'], row['wind_speed'], row['temperature'], base_cap)
        f_stat = get_risk_status(f_score)
        t_str = row['timestamp'].strftime('%I:%M %p')
        if status in ["Critical", "Risky"] and f_stat in ["Stable", "Moderate"] and not return_to_normal_time:
            return_to_normal_time = t_str
        if status in ["Stable", "Moderate"] and f_stat in ["Critical", "Risky"] and not high_load_time:
            high_load_time = t_str

    # ── Marquee Banner ──
    if status == "Critical":
        msg = f"CRITICAL: High chance of load shedding in {district} right now."
        if return_to_normal_time:
            msg += f" Grid expected to stabilize around {return_to_normal_time}."
        st.markdown(f'<div class="marquee"><div class="marquee-content">🚨 {msg} 🚨 {msg}</div></div>', unsafe_allow_html=True)
    elif status == "Risky":
        msg = f"UPDATE: Power demand is surging in {district}."
        if return_to_normal_time:
            msg += f" Expected to return to normal by {return_to_normal_time}."
        st.markdown(f'<div class="marquee" style="border-left-color: #ffb95f; background-color: rgba(202,129,0,0.2); color: #ffb95f;"><div class="marquee-content">⚡ {msg} ⚡ {msg}</div></div>', unsafe_allow_html=True)
    else:
        msg = f"UPDATE: Power grid is stable in {district}."
        if high_load_time:
            msg += f" However, expect high load around {high_load_time}. Plan accordingly."
        st.markdown(f'<div class="marquee" style="border-left-color: #4edea3; background-color: rgba(0,165,114,0.2); color: #4edea3; animation: none; white-space: normal;">✅ {msg}</div>', unsafe_allow_html=True)

    st.markdown("---")

    # ── Summary Metrics ──
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Grid Status", status, delta_color="off")
    with col2:
        st.metric("Current Power Demand", f"{int((curr_load / base_cap) * 100)}%", "Of Maximum Capacity")
    with col3:
        weather_icon = "🌧️" if curr_rain > 5 else "☀️"
        st.metric("Current Weather", f"{curr_temp:.1f} °C", f"{weather_icon} {curr_rain:.1f} mm rain")
    with col4:
        st.metric("Electricity Rate", f"₹{calculate_savings(current_row['hour'])[0]}/unit", "Time of Use Pricing")

    st.markdown("---")

    # ── Consumer Advice ──
    st.subheader("💡 Consumer Advice & Savings")
    col_adv1, col_adv2 = st.columns(2)

    recs = generate_recommendations(score, curr_load / base_cap, curr_rain, curr_wind, current_row['hour'])
    curr_rate, best_rate, shift_time = calculate_savings(current_row['hour'])

    with col_adv1:
        st.markdown("**System Alerts & Tips**")
        for alert in recs["alerts"]:
            if alert["type"] == "error":
                st.markdown(f'<div class="advice-error"><strong>{alert["title"]}</strong>: {alert["msg"]}</div>', unsafe_allow_html=True)
            elif alert["type"] == "warning":
                st.markdown(f'<div class="advice-error" style="border-color: #ffb95f; background: rgba(202,129,0,0.1); color: #ffb95f;"><strong>{alert["title"]}</strong>: {alert["msg"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="advice-safe"><strong>{alert["title"]}</strong>: {alert["msg"]}</div>', unsafe_allow_html=True)
        for tip in recs["tips"]:
            st.markdown(f'<div class="advice-safe" style="border-color: #adc6ff; background: rgba(77,142,255,0.1); color: #adc6ff;"><strong>{tip["title"]}</strong>: {tip["msg"]}</div>', unsafe_allow_html=True)

    with col_adv2:
        st.markdown("**Appliance Usage Guide**")
        if recs["appliances_to_avoid"]:
            st.markdown(f'<div class="advice-error">⛔ <strong>AVOID USING:</strong> {", ".join(recs["appliances_to_avoid"])}</div>', unsafe_allow_html=True)
        if recs["appliances_safe"]:
            st.markdown(f'<div class="advice-safe">✅ <strong>SAFE TO USE:</strong> {", ".join(recs["appliances_safe"])}</div>', unsafe_allow_html=True)

        st.markdown(f"""
        <div class="savings-box">
            <h4 style="margin-top:0; margin-bottom:8px; color: #dae2fd;">💰 Save Money</h4>
            <div style="font-size: 14px; color: #c2c6d6;">
                Current Rate: <strong style="color:#ffb4ab;">₹{curr_rate}/unit</strong><br/>
                Shift usage to <strong style="color:#4edea3;">{shift_time}</strong> and rate drops to <strong style="color:#adc6ff;">₹{best_rate}/unit</strong>.<br/><br/>
                <em>Example: Delaying Water Heater saves approx ₹{(curr_rate - best_rate) * 1.5:.1f}/hr!</em>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # ── Advanced Analytics ──
    with st.expander("🔬 View Advanced Grid Analytics (For Engineers)"):
        col_chart, col_shap = st.columns(2)

        with col_chart:
            st.subheader("24-Hour Load Forecast")
            fig = go.Figure()
            past_12_df = df_dist.iloc[current_idx - 12:current_idx]
            fig.add_trace(go.Scatter(x=past_12_df['timestamp'], y=past_12_df['load_mw'],
                                     mode='lines', name='Actual Load', line=dict(color='gray', width=2)))
            fig.add_trace(go.Scatter(x=next_24_df['timestamp'], y=next_24_df['predicted_load'],
                                     mode='lines+markers', name='Predicted Load', line=dict(color=status_color, width=3)))
            fig.add_trace(go.Scatter(x=pd.concat([past_12_df['timestamp'], next_24_df['timestamp']]),
                                     y=[base_cap] * 36, mode='lines', name='Maximum Capacity', line=dict(color='red', dash='dash')))
            fig.update_layout(
                template="plotly_dark", margin=dict(l=10, r=10, t=30, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis=dict(tickformat="%I:%M %p")
            )
            st.plotly_chart(fig, use_container_width=True)

        with col_shap:
            st.subheader("Risk Drivers (SHAP Explainer)")
            shap_res = get_shap_values(district, current_row.to_frame().T)
            if shap_res:
                shap_vals, expected = shap_res
                if isinstance(shap_vals, list):
                    shap_vals = shap_vals[0]
                friendly_names = {
                    "temperature": "High Temperature", "humidity": "Humidity",
                    "rainfall": "Current Rain", "wind_speed": "Wind Speed",
                    "hour": "Time of Day", "day_of_week": "Day of Week", "month": "Month",
                    "is_weekend": "Is Weekend", "is_monsoon": "Monsoon Season", "is_festival": "Festival Day",
                    "load_lag_1h": "Power Usage 1h Ago", "load_lag_24h": "Power Usage Yesterday",
                    "load_lag_168h": "Power Usage Last Week",
                    "rainfall_rolling_6h": "Rain over 6 Hours", "rainfall_rolling_12h": "Rain over 12 Hours",
                    "rainfall_rolling_24h": "Rain over 24 Hours"
                }
                features = [
                    "temperature", "humidity", "rainfall", "wind_speed",
                    "hour", "day_of_week", "month", "is_weekend", "is_monsoon", "is_festival",
                    "load_lag_1h", "load_lag_24h", "load_lag_168h",
                    "rainfall_rolling_6h", "rainfall_rolling_12h", "rainfall_rolling_24h"
                ]
                shap_df = pd.DataFrame({'Feature': [friendly_names.get(f, f) for f in features], 'Impact': shap_vals[0]})
                shap_df['Absolute_Impact'] = shap_df['Impact'].abs()
                shap_df = shap_df.sort_values(by='Absolute_Impact', ascending=False).head(8)
                fig_shap = px.bar(shap_df, x='Impact', y='Feature', orientation='h',
                                  color='Impact', color_continuous_scale=px.colors.diverging.RdBu)
                fig_shap.update_layout(template="plotly_dark", margin=dict(l=10, r=10, t=30, b=10),
                                       yaxis={'categoryorder': 'total ascending'})
                st.plotly_chart(fig_shap, use_container_width=True)
