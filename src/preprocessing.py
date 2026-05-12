import pandas as pd
import numpy as np
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config.settings import RAW_DATA_DIR, PROCESSED_DATA_DIR
from src.utils import get_logger

logger = get_logger("Preprocessing")

def load_and_clean_data(file_name="kerala_grid_data.csv"):
    logger.info("Loading and cleaning raw data...")
    file_path = RAW_DATA_DIR / file_name
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Raw data not found at {file_path}")
        
    df = pd.read_csv(file_path, parse_dates=['timestamp'])
    
    # Sort
    df = df.sort_values(by=['district', 'timestamp']).reset_index(drop=True)
    
    # Handle missing values if any
    df.fillna(method='ffill', inplace=True)
    
    logger.info("Data cleaned.")
    return df
