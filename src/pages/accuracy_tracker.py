"""
Page 4: Accuracy Tracker — Actual vs Predicted Load comparison.
OPTIMIZED: Cached predictions to avoid recomputing on every rerun.
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import datetime
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES
from src.prediction import predict_next_24h


@st.cache_data(ttl=600)
def _compute_accuracy(district, start_str, end_str, _df_json):
    """Run predictions across date range. Cached so it only runs once per config."""
    from io import StringIO
    df_dist = pd.read_json(StringIO(_df_json))
    df_dist['timestamp'] = pd.to_datetime(df_dist['timestamp'])
    df_dist = df_dist.sort_values('timestamp').reset_index(drop=True)

    start_date = pd.to_datetime(start_str).date()
    end_date = pd.to_datetime(end_str).date()

    mask = (df_dist['timestamp'].dt.date >= start_date) & (df_dist['timestamp'].dt.date <= end_date)
    df_range = df_dist[mask].copy()

    if len(df_range) < 48:
        return None

    actuals, predictions, timestamps = [], [], []

    for i in range(0, len(df_range) - 24, 24):
        block = df_range.iloc[i:i + 24].copy()
        if len(block) < 24:
            break
        preds = predict_next_24h(district, block)
        if preds is not None:
            actuals.extend(block['load_mw'].values.tolist())
            predictions.extend(preds.tolist())
            timestamps.extend(block['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist())

    if not actuals:
        return None

    return pd.DataFrame({
        'Timestamp': pd.to_datetime(timestamps),
        'Actual Load (MW)': actuals,
        'Predicted Load (MW)': predictions
    })


def render(lang, t, district, df):
    st.title("📊 Model Accuracy Tracker")
    st.markdown(f"**Compare actual grid load vs. XGBoost predictions for {district}.**")

    df_dist = df[df['district'] == district].sort_values('timestamp').reset_index(drop=True)

    available_dates = sorted(df_dist['timestamp'].dt.date.unique())
    if len(available_dates) < 10:
        st.warning("Not enough data for accuracy analysis.")
        return

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=available_dates[-8])
    with col2:
        end_date = st.date_input("End Date", value=available_dates[-2])

    # Compute predictions (CACHED — only runs once per district+dates combo)
    result_df = _compute_accuracy(
        district, str(start_date), str(end_date),
        df_dist.to_json()
    )

    if result_df is None:
        st.warning("Not enough data or model not trained. Adjust range or run `python src/train_model.py`.")
        return

    result_df['Error (MW)'] = result_df['Predicted Load (MW)'] - result_df['Actual Load (MW)']
    result_df['Abs Error'] = result_df['Error (MW)'].abs()

    # Metrics
    mae = result_df['Abs Error'].mean()
    rmse = np.sqrt((result_df['Error (MW)'] ** 2).mean())
    mape = (result_df['Abs Error'] / result_df['Actual Load (MW)'].replace(0, np.nan)).mean() * 100
    denom = ((result_df['Actual Load (MW)'] - result_df['Actual Load (MW)'].mean()) ** 2).sum()
    r2 = 1 - (result_df['Error (MW)'] ** 2).sum() / denom if denom > 0 else 0

    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("MAE", f"{mae:.1f} MW")
    with col2:
        st.metric("RMSE", f"{rmse:.1f} MW")
    with col3:
        st.metric("MAPE", f"{mape:.1f}%")
    with col4:
        st.metric("R² Score", f"{r2:.3f}")

    # Grade
    if mape < 5:
        grade, grade_color = "A+ Excellent", "#10B981"
    elif mape < 10:
        grade, grade_color = "A Very Good", "#10B981"
    elif mape < 15:
        grade, grade_color = "B Good", "#F59E0B"
    elif mape < 25:
        grade, grade_color = "C Fair", "#F59E0B"
    else:
        grade, grade_color = "D Needs Improvement", "#EF4444"

    st.markdown(f"""
    <div class="glass-card" style="text-align:center;">
        <h3 style="margin:0;">Model Accuracy Grade</h3>
        <span style="font-size:48px; font-weight:700; color:{grade_color};">{grade}</span>
        <p style="color:#c2c6d6; margin-top:8px;">Based on {len(result_df)} hourly predictions over {(end_date - start_date).days} days</p>
    </div>
    """, unsafe_allow_html=True)

    # Charts
    st.markdown("---")
    st.subheader("Actual vs Predicted Load")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=result_df['Timestamp'], y=result_df['Actual Load (MW)'],
                             mode='lines', name='Actual Load', line=dict(color='#adc6ff', width=2)))
    fig.add_trace(go.Scatter(x=result_df['Timestamp'], y=result_df['Predicted Load (MW)'],
                             mode='lines', name='Predicted Load', line=dict(color='#10B981', width=2, dash='dot')))
    fig.update_layout(template="plotly_dark", margin=dict(l=10, r=10, t=30, b=10), height=400,
                      xaxis=dict(tickformat="%b %d %I%p"), yaxis=dict(title="Load (MW)"),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                      paper_bgcolor='#0b1326', plot_bgcolor='rgba(11,19,38,0.5)')
    st.plotly_chart(fig, use_container_width=True)

    # Error histogram
    st.subheader("Error Distribution")
    fig_err = go.Figure()
    fig_err.add_trace(go.Histogram(x=result_df['Error (MW)'], nbinsx=40, marker_color='#adc6ff', opacity=0.75))
    fig_err.add_vline(x=0, line_width=2, line_dash="dash", line_color="#10B981")
    fig_err.update_layout(template="plotly_dark", margin=dict(l=10, r=10, t=30, b=10), height=300,
                          xaxis=dict(title="Error (MW)"), yaxis=dict(title="Frequency"),
                          paper_bgcolor='#0b1326', plot_bgcolor='rgba(11,19,38,0.5)')
    st.plotly_chart(fig_err, use_container_width=True)
