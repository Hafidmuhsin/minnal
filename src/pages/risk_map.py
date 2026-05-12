"""
Page 2: Interactive Risk Map — Choropleth of all Kerala districts.
OPTIMIZED: Uses batch weather API (1 call instead of 14) + cached computation.
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES, DISTRICT_COORDS, get_all_districts_weather, get_live_weather
from src.scoring_engine import calculate_grid_health_score, get_risk_status


@st.cache_data(ttl=300)
def _compute_all_scores(_df_hash, df_bytes):
    """Compute scores for all districts. Cached so switching pages is instant."""
    from io import StringIO
    df = pd.read_json(StringIO(df_bytes))
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # Batch fetch weather (1 API call for all 14 districts)
    all_weather = get_all_districts_weather()

    results = []
    for dist in DISTRICT_CAPACITIES:
        base_cap = DISTRICT_CAPACITIES[dist]
        lat, lon = DISTRICT_COORDS[dist]

        df_d = df[df['district'] == dist].sort_values('timestamp')
        if len(df_d) == 0:
            continue
        latest = df_d.iloc[-1]
        curr_load = latest['load_mw']

        weather = all_weather.get(dist) or get_live_weather(dist)
        if weather:
            curr_rain, curr_wind, curr_temp = weather['rainfall'], weather['wind_speed'], weather['temperature']
        else:
            curr_rain, curr_wind, curr_temp = latest['rainfall'], latest['wind_speed'], latest['temperature']

        score = calculate_grid_health_score(curr_load, curr_rain, curr_wind, curr_temp, base_cap)
        status = get_risk_status(score)
        load_pct = int((curr_load / base_cap) * 100)

        results.append({
            'District': dist, 'Latitude': lat, 'Longitude': lon,
            'Score': score, 'Status': status, 'Load %': load_pct,
            'Temperature': f"{curr_temp:.1f}°C",
            'Rainfall': f"{curr_rain:.1f} mm",
            'Wind': f"{curr_wind:.1f} km/h",
            'Load MW': f"{curr_load:.0f}", 'Capacity MW': base_cap
        })
    return pd.DataFrame(results)


def render(lang, t, district, df):
    st.title("🗺️ Kerala Grid Risk Map")
    st.markdown("**Real-time grid health across all 14 districts — powered by live Open-Meteo weather data.**")

    # Compute all scores (cached)
    df_hash = hash(len(df))
    map_df = _compute_all_scores(df_hash, df.to_json())

    color_map = {"Stable": "#10B981", "Moderate": "#F59E0B", "Risky": "#EF4444", "Critical": "#991B1B"}
    map_df['Color'] = map_df['Status'].map(color_map)

    # Summary Row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🟢 Stable", f"{len(map_df[map_df['Status'] == 'Stable'])} Districts")
    with col2:
        st.metric("🟡 Moderate", f"{len(map_df[map_df['Status'] == 'Moderate'])} Districts")
    with col3:
        st.metric("🟠 Risky", f"{len(map_df[map_df['Status'] == 'Risky'])} Districts")
    with col4:
        st.metric("🔴 Critical", f"{len(map_df[map_df['Status'] == 'Critical'])} Districts")

    st.markdown("---")

    # Scatter Mapbox
    fig = go.Figure()
    for status_val in ["Stable", "Moderate", "Risky", "Critical"]:
        sub = map_df[map_df['Status'] == status_val]
        if len(sub) == 0:
            continue
        fig.add_trace(go.Scattermapbox(
            lat=sub['Latitude'], lon=sub['Longitude'],
            mode='markers+text',
            marker=dict(
                size=sub['Score'].apply(lambda s: max(20, 50 - s * 0.3)),
                color=color_map[status_val], opacity=0.85, sizemode='diameter'
            ),
            text=sub['District'], textposition="top center",
            textfont=dict(size=12, color='white'),
            hovertemplate=(
                "<b>%{text}</b><br>Score: %{customdata[0]}<br>Status: %{customdata[1]}<br>"
                "Load: %{customdata[2]}%<br>Temp: %{customdata[3]}<br>"
                "Rain: %{customdata[4]}<br>Wind: %{customdata[5]}<extra></extra>"
            ),
            customdata=sub[['Score', 'Status', 'Load %', 'Temperature', 'Rainfall', 'Wind']].values,
            name=status_val,
        ))

    fig.update_layout(
        mapbox=dict(style="carto-darkmatter", center=dict(lat=10.5, lon=76.3), zoom=6.3),
        margin=dict(l=0, r=0, t=0, b=0), height=600, showlegend=True,
        legend=dict(bgcolor='rgba(6,14,32,0.8)', font=dict(color='#dae2fd', size=13),
                    bordercolor='rgba(255,255,255,0.1)', borderwidth=1),
        paper_bgcolor='#0b1326', plot_bgcolor='#0b1326'
    )
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("📋 District Details")
    display_df = map_df[['District', 'Score', 'Status', 'Load %', 'Load MW', 'Capacity MW', 'Temperature', 'Rainfall', 'Wind']].copy()
    display_df = display_df.sort_values('Score', ascending=True).reset_index(drop=True)
    st.dataframe(display_df, use_container_width=True, height=400)
