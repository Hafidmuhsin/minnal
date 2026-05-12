import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
RAW_DATA_DIR = DATA_DIR / 'raw'
PROCESSED_DATA_DIR = DATA_DIR / 'processed'
MODEL_DIR = BASE_DIR / 'models' / 'trained_models'

# Create directories if they don't exist
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Districts for Kerala Focus
DISTRICTS = [
    "Thiruvananthapuram",
    "Kollam",
    "Pathanamthitta",
    "Alappuzha",
    "Kottayam",
    "Idukki",
    "Ernakulam",
    "Thrissur",
    "Palakkad",
    "Malappuram",
    "Kozhikode",
    "Wayanad",
    "Kannur",
    "Kasaragod"
]

# Feature sets
WEATHER_FEATURES = ["temperature", "humidity", "rainfall", "wind_speed"]
TEMPORAL_FEATURES = ["hour", "day_of_week", "month", "is_weekend", "is_monsoon", "is_festival"]
LAG_FEATURES = ["load_lag_1h", "load_lag_24h", "load_lag_168h"]
ROLLING_FEATURES = ["rainfall_rolling_6h", "rainfall_rolling_12h", "rainfall_rolling_24h"]

TARGET_COL = "load_mw"

# Default Model Parameters
XGB_PARAMS = {
    'n_estimators': 200,
    'learning_rate': 0.05,
    'max_depth': 6,
    'random_state': 42
}

LGBM_PARAMS = {
    'n_estimators': 200,
    'learning_rate': 0.05,
    'max_depth': 6,
    'random_state': 42
}
