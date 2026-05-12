import pandas as pd
import numpy as np
import os
import sys

# Add root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config.settings import DISTRICTS, RAW_DATA_DIR
from src.utils import get_logger

logger = get_logger("DataCollection")

def generate_synthetic_data(start_date="2022-01-01", end_date="2026-12-31"):
    """
    Generates REALISTIC synthetic hourly weather and load data for Kerala districts.
    
    Improvements over v1:
    - 8-12% random noise (was 2%) to prevent trivial lag-feature leakage
    - Year-over-year demand growth (1.5%/year, matches real Kerala CAGR)
    - Random event spikes (festivals, industrial surges, outage recovery)
    - Inter-hour volatility (load doesn't just step, it fluctuates)
    - District-specific weather correlation strength
    """
    logger.info(f"Generating realistic synthetic data from {start_date} to {end_date}...")

    date_rng = pd.date_range(start=start_date, end=end_date, freq='H')[:-1]
    df_list = []

    district_base_load = {
        "Thiruvananthapuram": 750, "Kollam": 450, "Pathanamthitta": 250,
        "Alappuzha": 350, "Kottayam": 400, "Idukki": 200,
        "Ernakulam": 800, "Thrissur": 650, "Palakkad": 550,
        "Malappuram": 600, "Kozhikode": 600, "Wayanad": 150,
        "Kannur": 450, "Kasaragod": 300
    }

    # District-specific noise profiles (more urban = more volatile)
    noise_profiles = {
        "Thiruvananthapuram": 0.10, "Kollam": 0.08, "Pathanamthitta": 0.07,
        "Alappuzha": 0.07, "Kottayam": 0.08, "Idukki": 0.09,
        "Ernakulam": 0.12, "Thrissur": 0.09, "Palakkad": 0.08,
        "Malappuram": 0.08, "Kozhikode": 0.10, "Wayanad": 0.09,
        "Kannur": 0.08, "Kasaragod": 0.07
    }

    for district in DISTRICTS:
        logger.info(f"Processing district: {district}")
        np.random.seed(42 + len(district))

        df = pd.DataFrame(date_rng, columns=['timestamp'])
        df['district'] = district

        n = len(df)
        df['hour'] = df['timestamp'].dt.hour
        df['month'] = df['timestamp'].dt.month
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['year'] = df['timestamp'].dt.year

        # ── WEATHER GENERATION (same as before, proven realistic) ──
        temp_seasonality = -3 * np.cos(2 * np.pi * (df['month'] - 1) / 12)
        temp_seasonality += np.where(df['month'].isin([3, 4, 5]), 4, 0)
        temp_seasonality -= np.where(df['month'].isin([6, 7, 8, 9]), 3, 0)
        temp_daily = -4 * np.cos(2 * np.pi * (df['hour'] - 4) / 24)
        df['temperature'] = 28 + temp_seasonality + temp_daily + np.random.normal(0, 1.5, n)

        humidity_seasonality = np.where(df['month'].isin([6, 7, 8, 9, 10]), 85, 70)
        df['humidity'] = humidity_seasonality + np.random.normal(0, 6, n)
        df['humidity'] = df['humidity'].clip(40, 100)

        is_monsoon = df['month'].isin([6, 7, 8, 9])
        prob_rain = np.where(is_monsoon, 0.4, 0.05)
        rain_mask = np.random.rand(n) < prob_rain
        df['rainfall'] = np.where(rain_mask, np.random.exponential(10, n), 0)
        if district in ["Idukki", "Wayanad"]:
            df['rainfall'] = df['rainfall'] * 1.5

        df['wind_speed'] = 5 + np.where(is_monsoon, 15, 0) + np.random.normal(0, 4, n)
        df['wind_speed'] = df['wind_speed'].clip(0, 80)

        # ── LOAD GENERATION (IMPROVED — realistic complexity) ──
        base = district_base_load[district]
        noise_pct = noise_profiles[district]

        # 1. Year-over-year growth (1.5% CAGR, matches real Kerala data)
        years_since_start = (df['year'] - 2022).values.astype(float)
        growth_factor = 1.0 + 0.015 * years_since_start

        # 2. Daily pattern with smoother transitions (not a step function)
        hour = df['hour'].values.astype(float)
        # Morning ramp (6-9), daytime plateau (9-17), evening peak (17-22), night valley (22-6)
        daily_pattern = np.zeros(n)
        daily_pattern += 0.30 * base * np.exp(-0.5 * ((hour - 20) / 2.0) ** 2)  # Evening peak (Gaussian)
        daily_pattern += 0.12 * base * np.exp(-0.5 * ((hour - 13) / 3.0) ** 2)  # Afternoon hump
        daily_pattern -= 0.08 * base * np.exp(-0.5 * ((hour - 4) / 2.0) ** 2)   # Night valley

        # 3. Temperature-driven AC load (non-linear)
        temp_vals = df['temperature'].values
        temp_diff = np.maximum(temp_vals - 30, 0)
        temp_effect = temp_diff ** 1.3 * 0.03 * base

        # 4. Rainfall effect (more complex: initial spike, then decline)
        rain_vals = df['rainfall'].values
        rain_effect = rain_vals * 0.008 * base

        # 5. Weekend/holiday effect
        dow = df['day_of_week'].values
        weekend_effect = np.where(dow >= 5, -0.06 * base, 0)
        # Sundays even less
        weekend_effect = np.where(dow == 6, -0.10 * base, weekend_effect)

        # 6. Monsoon season effect (slightly higher base due to pumps, lighting)
        monsoon_effect = np.where(is_monsoon.values, 0.03 * base, 0)

        # 7. Random event spikes (festivals, industrial bursts, outage recovery)
        event_mask = np.random.rand(n) < 0.003  # ~0.3% of hours have events
        event_spikes = np.where(event_mask, np.random.uniform(0.05, 0.20, n) * base, 0)

        # 8. Festival periods (Onam Aug-Sep, Vishu Apr, Christmas Dec, Ramadan varies)
        festival_months = df['month'].isin([4, 8, 9, 12])
        festival_effect = np.where(festival_months, 0.05 * base, 0)

        # 9. Auto-correlated noise (realistic — load doesn't jump randomly)
        #    Use a random walk component + white noise
        white_noise = np.random.normal(0, noise_pct * base * 0.6, n)
        random_walk = np.zeros(n)
        random_walk[0] = 0
        for i in range(1, n):
            random_walk[i] = 0.85 * random_walk[i - 1] + np.random.normal(0, noise_pct * base * 0.4)
        total_noise = white_noise + random_walk

        # Combine
        df['load_mw'] = (
            base * growth_factor
            + daily_pattern
            + temp_effect
            + rain_effect
            + weekend_effect
            + monsoon_effect
            + event_spikes
            + festival_effect
            + total_noise
        )
        df['load_mw'] = df['load_mw'].clip(lower=0.4 * base)

        df = df.drop(columns=['year'])
        df_list.append(df)

    final_df = pd.concat(df_list, ignore_index=True)
    final_df = final_df.sort_values(by=['district', 'timestamp'])

    out_path = RAW_DATA_DIR / 'kerala_grid_data.csv'
    final_df.to_csv(out_path, index=False)
    logger.info(f"Realistic synthetic data generated and saved to {out_path}")
    return out_path


if __name__ == "__main__":
    generate_synthetic_data()
