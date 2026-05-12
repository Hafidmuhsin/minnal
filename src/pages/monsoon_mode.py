"""
Page 5: Monsoon Mode — Advanced Weather Event Correlator.
Uses REAL 7-day hourly forecast from Open-Meteo to detect extreme weather
and calculate Transformer Failure Risk.
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import datetime
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES, DISTRICT_COORDS, get_extended_weather, get_live_weather
from src.scoring_engine import calculate_grid_health_score, get_risk_status

# Thresholds
HEAVY_RAIN_MM = 15.0   # mm/hr
EXTREME_RAIN_MM = 50.0
HIGH_WIND_KMH = 30.0
EXTREME_WIND_KMH = 50.0


def calculate_transformer_risk(rain, wind, temperature, load_pct):
    """
    Calculates Transformer Failure Risk (0-100%).
    Based on real engineering factors:
    - Oil-immersed transformers degrade with waterlogging + overload
    - High wind can cause tree-fall on 11kV lines
    - High temperature + load causes winding insulation stress
    """
    risk = 0

    # Rain flooding risk
    if rain > EXTREME_RAIN_MM:
        risk += 35
    elif rain > HEAVY_RAIN_MM:
        risk += 15
    elif rain > 5:
        risk += 5

    # Wind damage risk
    if wind > EXTREME_WIND_KMH:
        risk += 30
    elif wind > HIGH_WIND_KMH:
        risk += 15
    elif wind > 15:
        risk += 5

    # Thermal overload
    if temperature > 35 and load_pct > 85:
        risk += 20
    elif temperature > 32 and load_pct > 90:
        risk += 15
    elif load_pct > 95:
        risk += 10

    # Combined extreme
    if rain > HEAVY_RAIN_MM and wind > HIGH_WIND_KMH:
        risk += 10  # Compound risk bonus

    return min(risk, 100)


def render(lang, t, district, df):
    st.title("🌧️ Monsoon Mode: Weather Risk Correlator")

    base_cap = DISTRICT_CAPACITIES[district]

    # ── Get current live weather ──
    live = get_live_weather(district)
    if live:
        curr_rain = live['rainfall']
        curr_wind = live['wind_speed']
        curr_temp = live['temperature']
    else:
        df_d = df[df['district'] == district].sort_values('timestamp')
        latest = df_d.iloc[-1]
        curr_rain = latest['rainfall']
        curr_wind = latest['wind_speed']
        curr_temp = latest['temperature']

    # Get load
    df_d = df[df['district'] == district].sort_values('timestamp')
    curr_load = df_d.iloc[-1]['load_mw']
    load_pct = int((curr_load / base_cap) * 100)

    # Transformer risk
    tx_risk = calculate_transformer_risk(curr_rain, curr_wind, curr_temp, load_pct)

    # ── Alert Banner ──
    is_monsoon_active = curr_rain > HEAVY_RAIN_MM or curr_wind > HIGH_WIND_KMH
    if is_monsoon_active:
        st.markdown(f"""
        <div class="marquee" style="border-left-color: #EF4444; background-color: rgba(239,68,68,0.15); color: #fca5a5;">
            <div class="marquee-content">🌊 MONSOON MODE ACTIVE — Heavy weather detected in {district}!
            Rainfall: {curr_rain:.1f}mm/hr · Wind: {curr_wind:.1f}km/h · Transformer Risk: {tx_risk}% 🌊
            MONSOON MODE ACTIVE — Heavy weather detected in {district}!</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="glass-card" style="border-left: 4px solid #10B981;">
            <span style="font-size:20px;">☀️</span> <strong style="color:#10B981;">Weather is within safe limits in {district}.</strong>
            <span style="color:#c2c6d6;">Monitoring continues — this page will alert you when monsoon conditions are detected.</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # ── Current Status ──
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        rain_icon = "🌧️" if curr_rain > 5 else "☁️" if curr_rain > 0 else "☀️"
        st.metric(f"{rain_icon} Rainfall", f"{curr_rain:.1f} mm/hr",
                  "HEAVY" if curr_rain > HEAVY_RAIN_MM else "Normal")
    with col2:
        wind_icon = "🌪️" if curr_wind > HIGH_WIND_KMH else "💨"
        st.metric(f"{wind_icon} Wind Speed", f"{curr_wind:.1f} km/h",
                  "DANGEROUS" if curr_wind > EXTREME_WIND_KMH else "High" if curr_wind > HIGH_WIND_KMH else "Normal")
    with col3:
        st.metric("🌡️ Temperature", f"{curr_temp:.1f}°C",
                  "Heatwave" if curr_temp > 35 else "Normal")
    with col4:
        risk_color = "#EF4444" if tx_risk > 50 else "#F59E0B" if tx_risk > 25 else "#10B981"
        st.metric("⚡ Transformer Risk", f"{tx_risk}%",
                  "CRITICAL" if tx_risk > 50 else "Elevated" if tx_risk > 25 else "Low")

    # ── Transformer Risk Gauge ──
    st.markdown("---")
    col_g1, col_g2 = st.columns([1, 2])

    with col_g1:
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=tx_risk,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Transformer Failure Risk", 'font': {'color': '#adc6ff', 'size': 16}},
            number={'suffix': '%', 'font': {'color': '#dae2fd', 'size': 40}},
            gauge={
                'axis': {'range': [0, 100], 'tickcolor': '#adc6ff'},
                'bar': {'color': risk_color},
                'steps': [
                    {'range': [0, 25], 'color': 'rgba(16,185,129,0.2)'},
                    {'range': [25, 50], 'color': 'rgba(245,158,11,0.2)'},
                    {'range': [50, 75], 'color': 'rgba(239,68,68,0.2)'},
                    {'range': [75, 100], 'color': 'rgba(153,27,27,0.3)'},
                ],
                'threshold': {
                    'line': {'color': '#EF4444', 'width': 3},
                    'thickness': 0.8,
                    'value': 50
                }
            }
        ))
        fig_gauge.update_layout(
            height=280,
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor='#0b1326',
            font={'color': '#dae2fd'}
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_g2:
        # Risk breakdown
        st.markdown("#### Risk Factor Breakdown")
        factors = []
        if curr_rain > EXTREME_RAIN_MM:
            factors.append(("Extreme Rainfall (>50mm/hr)", 35, "#EF4444"))
        elif curr_rain > HEAVY_RAIN_MM:
            factors.append(("Heavy Rainfall (>15mm/hr)", 15, "#F59E0B"))
        elif curr_rain > 5:
            factors.append(("Moderate Rainfall", 5, "#10B981"))
        else:
            factors.append(("No Significant Rainfall", 0, "#10B981"))

        if curr_wind > EXTREME_WIND_KMH:
            factors.append(("Extreme Wind (>50km/h)", 30, "#EF4444"))
        elif curr_wind > HIGH_WIND_KMH:
            factors.append(("High Wind (>30km/h)", 15, "#F59E0B"))
        else:
            factors.append(("Normal Wind", 0, "#10B981"))

        if curr_temp > 35 and load_pct > 85:
            factors.append(("Thermal Overload (Heat + High Load)", 20, "#EF4444"))
        elif load_pct > 90:
            factors.append(("High Grid Load", 10, "#F59E0B"))
        else:
            factors.append(("Grid Load Normal", 0, "#10B981"))

        for name, contribution, color in factors:
            st.markdown(f"""
            <div style="display:flex; align-items:center; margin-bottom:8px;">
                <div style="width:12px; height:12px; border-radius:50%; background:{color}; margin-right:10px;"></div>
                <span style="color:#dae2fd; flex:1;">{name}</span>
                <strong style="color:{color};">+{contribution}%</strong>
            </div>
            """, unsafe_allow_html=True)

    # ── 7-Day Forecast ──
    st.markdown("---")
    st.subheader("📅 7-Day Weather Forecast")

    forecast_data = get_extended_weather(district)
    if forecast_data and 'hourly' in forecast_data:
        hourly = forecast_data['hourly']
        fc_df = pd.DataFrame({
            'Timestamp': pd.to_datetime(hourly['time']),
            'Temperature': hourly.get('temperature_2m', []),
            'Rainfall': hourly.get('rain', []),
            'Wind': hourly.get('wind_speed_10m', []),
            'Humidity': hourly.get('relative_humidity_2m', [])
        })

        fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                            subplot_titles=("Rainfall (mm/hr)", "Wind Speed (km/h)", "Temperature (°C)"))

        fig.add_trace(go.Bar(x=fc_df['Timestamp'], y=fc_df['Rainfall'],
                             marker_color='#60A5FA', name='Rainfall', opacity=0.7), row=1, col=1)
        fig.add_hline(y=HEAVY_RAIN_MM, line_dash="dash", line_color="#EF4444", row=1, col=1,
                      annotation_text="Heavy Rain Threshold")

        fig.add_trace(go.Scatter(x=fc_df['Timestamp'], y=fc_df['Wind'],
                                 line=dict(color='#F59E0B', width=1.5), name='Wind'), row=2, col=1)
        fig.add_hline(y=HIGH_WIND_KMH, line_dash="dash", line_color="#EF4444", row=2, col=1,
                      annotation_text="High Wind Threshold")

        fig.add_trace(go.Scatter(x=fc_df['Timestamp'], y=fc_df['Temperature'],
                                 line=dict(color='#10B981', width=1.5), name='Temperature'), row=3, col=1)

        fig.update_layout(
            template="plotly_dark", height=600,
            margin=dict(l=10, r=10, t=40, b=10),
            showlegend=False,
            paper_bgcolor='#0b1326',
            plot_bgcolor='rgba(11,19,38,0.5)'
        )
        st.plotly_chart(fig, use_container_width=True)

        # ── High-Risk Hours ──
        danger_hours = fc_df[(fc_df['Rainfall'] > HEAVY_RAIN_MM) | (fc_df['Wind'] > HIGH_WIND_KMH)]
        if len(danger_hours) > 0:
            st.markdown("#### ⚠️ High-Risk Hours in Next 7 Days")
            for _, row in danger_hours.head(10).iterrows():
                reasons = []
                if row['Rainfall'] > HEAVY_RAIN_MM:
                    reasons.append(f"Rain: {row['Rainfall']:.1f}mm")
                if row['Wind'] > HIGH_WIND_KMH:
                    reasons.append(f"Wind: {row['Wind']:.1f}km/h")
                time_str = row['Timestamp'].strftime('%a %b %d, %I:%M %p')
                st.markdown(f'<div class="advice-error">🚨 <strong>{time_str}</strong> — {" · ".join(reasons)}</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="advice-safe">✅ <strong>No extreme weather events predicted in the next 7 days.</strong></div>', unsafe_allow_html=True)
    else:
        st.info("Could not fetch 7-day forecast. Check your internet connection.")
