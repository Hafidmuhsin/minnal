import pandas as pd
import numpy as np
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config.settings import PROCESSED_DATA_DIR, TEMPORAL_FEATURES, WEATHER_FEATURES, LAG_FEATURES, ROLLING_FEATURES
from src.utils import get_logger

logger = get_logger("FeatureEngineering")

def create_features(df):
    logger.info("Starting feature engineering...")
    df = df.copy()
    
    # Ensure sorted
    df = df.sort_values(by=['district', 'timestamp'])
    
    # 1. Temporal Features
    df['hour'] = df['timestamp'].dt.hour
    df['month'] = df['timestamp'].dt.month
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['is_weekend'] = df['day_of_week'].apply(lambda x: 1 if x >= 5 else 0)
    df['is_monsoon'] = df['month'].isin([6, 7, 8, 9]).astype(int)
    
    # Mock Festival Flags (Onam - Aug/Sep, Vishu - Apr)
    df['is_festival'] = df['month'].isin([4, 8, 9]).astype(int)
    
    # 2. Lag Features
    # Group by district and calculate shifts
    logger.info("Generating lag features...")
    for lag, name in zip([1, 24, 168], ['load_lag_1h', 'load_lag_24h', 'load_lag_168h']):
        df[name] = df.groupby('district')['load_mw'].shift(lag)
        
    # 3. Rolling Features for Rainfall
    logger.info("Generating rolling features...")
    for window, name in zip([6, 12, 24], ['rainfall_rolling_6h', 'rainfall_rolling_12h', 'rainfall_rolling_24h']):
        df[name] = df.groupby('district')['rainfall'].transform(lambda x: x.rolling(window, min_periods=1).mean())
        
    # Drop rows with NaN (due to lags)
    df = df.dropna().reset_index(drop=True)
    
    logger.info(f"Feature engineering complete. Final shape: {df.shape}")
    return df

def save_processed_data(df, file_name="kerala_grid_features.csv"):
    out_path = PROCESSED_DATA_DIR / file_name
    df.to_csv(out_path, index=False)
    logger.info(f"Saved processed features to {out_path}")
    return out_path

if __name__ == "__main__":
    from src.preprocessing import load_and_clean_data
    df = load_and_clean_data()
    df_features = create_features(df)
    save_processed_data(df_features)
