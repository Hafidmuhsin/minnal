"""
Prediction module — optimized with st.cache_resource for model persistence.
Models are loaded ONCE into memory and reused across all reruns.
"""
import os
import sys
import pandas as pd
import numpy as np
import streamlit as st

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config.settings import MODEL_DIR

FEATURES = [
    "temperature", "humidity", "rainfall", "wind_speed",
    "hour", "day_of_week", "month", "is_weekend", "is_monsoon", "is_festival",
    "load_lag_1h", "load_lag_24h", "load_lag_168h",
    "rainfall_rolling_6h", "rainfall_rolling_12h", "rainfall_rolling_24h"
]

@st.cache_resource
def _load_model(district):
    """Load model ONCE into memory — persists across all Streamlit reruns."""
    import joblib
    xgb_path = MODEL_DIR / f"xgb_model_{district}.joblib"
    if os.path.exists(xgb_path):
        return joblib.load(xgb_path)
    return None

@st.cache_resource
def _load_explainer(district):
    """Load SHAP TreeExplainer ONCE — this is the most expensive operation."""
    import shap
    model = _load_model(district)
    if model is None:
        return None
    return shap.TreeExplainer(model)

def predict_next_24h(district, current_features_df):
    """Predicts load for the next 24 hours. Model stays in RAM."""
    model = _load_model(district)
    if not model:
        return None
    return model.predict(current_features_df[FEATURES])

def get_shap_values(district, df_sample):
    """Returns SHAP explanation. Explainer stays in RAM."""
    explainer = _load_explainer(district)
    if explainer is None:
        return None
    shap_vals = explainer.shap_values(df_sample[FEATURES].astype(float))
    return shap_vals, explainer.expected_value
