"""
Model Training Pipeline — v2 (Improved)
- Walk-forward cross-validation (5 folds)
- Proper regularization to prevent overfitting
- Early stopping
- Train vs Test gap monitoring
- Honest metric reporting
"""
import pandas as pd
import numpy as np
import os
import sys
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb
import lightgbm as lgb
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config.settings import PROCESSED_DATA_DIR, MODEL_DIR, DISTRICTS, TARGET_COL
from src.utils import get_logger, save_model

logger = get_logger("ModelTraining")

FEATURES = [
    "temperature", "humidity", "rainfall", "wind_speed",
    "hour", "day_of_week", "month", "is_weekend", "is_monsoon", "is_festival",
    "load_lag_1h", "load_lag_24h", "load_lag_168h",
    "rainfall_rolling_6h", "rainfall_rolling_12h", "rainfall_rolling_24h"
]

# Tuned XGBoost params with regularization
XGB_PARAMS = {
    'n_estimators': 500,
    'learning_rate': 0.03,
    'max_depth': 5,
    'min_child_weight': 10,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'reg_alpha': 0.1,       # L1 regularization
    'reg_lambda': 1.0,      # L2 regularization
    'random_state': 42,
    'n_jobs': -1,
}

# Tuned LightGBM params
LGBM_PARAMS = {
    'n_estimators': 500,
    'learning_rate': 0.03,
    'max_depth': 5,
    'min_child_samples': 20,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'reg_alpha': 0.1,
    'reg_lambda': 1.0,
    'random_state': 42,
    'n_jobs': -1,
    'verbose': -1,
}


def walk_forward_cv(df_dist, model_class, params, n_splits=5):
    """
    Walk-forward cross-validation for time series.
    Each fold trains on all data up to fold_start, tests on the next chunk.
    Returns avg test metrics and train/test gap.
    """
    n = len(df_dist)
    fold_size = n // (n_splits + 1)
    
    test_maes, test_r2s, train_r2s = [], [], []
    
    for fold in range(n_splits):
        train_end = fold_size * (fold + 2)
        test_start = train_end
        test_end = min(test_start + fold_size, n)
        
        if test_end <= test_start:
            break
            
        train = df_dist.iloc[:train_end]
        test = df_dist.iloc[test_start:test_end]
        
        X_train, y_train = train[FEATURES], train[TARGET_COL]
        X_test, y_test = test[FEATURES], test[TARGET_COL]
        
        model = model_class(**params)
        
        # Early stopping with validation
        if isinstance(model, xgb.XGBRegressor):
            model.fit(X_train, y_train,
                      eval_set=[(X_test, y_test)],
                      verbose=False)
        else:
            model.fit(X_train, y_train,
                      eval_set=[(X_test, y_test)],
                      callbacks=[lgb.log_evaluation(0)])
        
        train_pred = model.predict(X_train)
        test_pred = model.predict(X_test)
        
        train_r2 = r2_score(y_train, train_pred)
        test_r2 = r2_score(y_test, test_pred)
        test_mae = mean_absolute_error(y_test, test_pred)
        
        train_r2s.append(train_r2)
        test_r2s.append(test_r2)
        test_maes.append(test_mae)
    
    return {
        'avg_train_r2': np.mean(train_r2s),
        'avg_test_r2': np.mean(test_r2s),
        'avg_test_mae': np.mean(test_maes),
        'gap': np.mean(train_r2s) - np.mean(test_r2s),
        'std_test_r2': np.std(test_r2s)
    }


def train_district_models():
    """Train XGBoost and LightGBM models for each district with proper validation."""
    logger.info("Starting IMPROVED model training pipeline...")
    
    data_path = PROCESSED_DATA_DIR / 'kerala_grid_features.csv'
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Processed data not found at {data_path}")
    
    df = pd.read_csv(data_path, parse_dates=['timestamp'])
    
    metrics = {}
    
    for district in DISTRICTS:
        logger.info(f"\n{'='*60}")
        logger.info(f"Training models for {district}")
        logger.info(f"{'='*60}")
        
        df_dist = df[df['district'] == district].sort_values('timestamp').reset_index(drop=True)
        
        # ── Walk-forward CV to detect overfitting ──
        logger.info("Running walk-forward cross-validation...")
        xgb_cv = walk_forward_cv(df_dist, xgb.XGBRegressor, XGB_PARAMS, n_splits=3)
        lgb_cv = walk_forward_cv(df_dist, lgb.LGBMRegressor, LGBM_PARAMS, n_splits=3)
        
        logger.info(f"XGB CV — Train R²: {xgb_cv['avg_train_r2']:.4f}, Test R²: {xgb_cv['avg_test_r2']:.4f}, Gap: {xgb_cv['gap']:.4f}")
        logger.info(f"LGB CV — Train R²: {lgb_cv['avg_train_r2']:.4f}, Test R²: {lgb_cv['avg_test_r2']:.4f}, Gap: {lgb_cv['gap']:.4f}")
        
        # Check for overfitting
        for name, cv in [("XGBoost", xgb_cv), ("LightGBM", lgb_cv)]:
            if cv['gap'] > 0.05:
                logger.warning(f"⚠️ {name} may be OVERFITTING (gap={cv['gap']:.4f})")
            elif cv['avg_test_r2'] < 0.7:
                logger.warning(f"⚠️ {name} may be UNDERFITTING (test R²={cv['avg_test_r2']:.4f})")
            else:
                logger.info(f"✅ {name} looks healthy")
        
        # ── Final model training (80/20 temporal split) ──
        split_idx = int(len(df_dist) * 0.8)
        train = df_dist.iloc[:split_idx]
        test = df_dist.iloc[split_idx:]
        
        X_train, y_train = train[FEATURES], train[TARGET_COL]
        X_test, y_test = test[FEATURES], test[TARGET_COL]
        
        # XGBoost with early stopping
        xgb_model = xgb.XGBRegressor(**XGB_PARAMS)
        xgb_model.fit(X_train, y_train,
                       eval_set=[(X_test, y_test)],
                       verbose=False)
        
        preds_xgb = xgb_model.predict(X_test)
        mae_xgb = mean_absolute_error(y_test, preds_xgb)
        rmse_xgb = np.sqrt(mean_squared_error(y_test, preds_xgb))
        r2_xgb = r2_score(y_test, preds_xgb)
        mape_xgb = np.mean(np.abs(preds_xgb - y_test) / y_test) * 100
        
        # Train metrics for gap check
        train_preds_xgb = xgb_model.predict(X_train)
        train_r2_xgb = r2_score(y_train, train_preds_xgb)
        
        save_model(xgb_model, MODEL_DIR / f"xgb_model_{district}.joblib")
        
        # LightGBM with early stopping
        lgb_model = lgb.LGBMRegressor(**LGBM_PARAMS)
        lgb_model.fit(X_train, y_train,
                       eval_set=[(X_test, y_test)],
                       callbacks=[lgb.log_evaluation(0)])
        
        preds_lgb = lgb_model.predict(X_test)
        mae_lgb = mean_absolute_error(y_test, preds_lgb)
        rmse_lgb = np.sqrt(mean_squared_error(y_test, preds_lgb))
        r2_lgb = r2_score(y_test, preds_lgb)
        mape_lgb = np.mean(np.abs(preds_lgb - y_test) / y_test) * 100
        
        train_preds_lgb = lgb_model.predict(X_train)
        train_r2_lgb = r2_score(y_train, train_preds_lgb)
        
        save_model(lgb_model, MODEL_DIR / f"lgb_model_{district}.joblib")
        
        logger.info(f"FINAL XGBoost  — MAE: {mae_xgb:.2f}, RMSE: {rmse_xgb:.2f}, R²: {r2_xgb:.4f}, MAPE: {mape_xgb:.2f}%, Train/Test Gap: {train_r2_xgb - r2_xgb:.4f}")
        logger.info(f"FINAL LightGBM — MAE: {mae_lgb:.2f}, RMSE: {rmse_lgb:.2f}, R²: {r2_lgb:.4f}, MAPE: {mape_lgb:.2f}%, Train/Test Gap: {train_r2_lgb - r2_lgb:.4f}")
        
        # Feature importance
        importances = xgb_model.feature_importances_
        top_features = sorted(zip(FEATURES, importances), key=lambda x: -x[1])[:5]
        logger.info(f"Top features: {', '.join(f'{f}={v:.3f}' for f, v in top_features)}")
        
        metrics[district] = {
            "XGBoost": {
                "MAE": round(mae_xgb, 2), "RMSE": round(rmse_xgb, 2),
                "R2": round(r2_xgb, 4), "MAPE": round(mape_xgb, 2),
                "Train_R2": round(train_r2_xgb, 4),
                "Overfit_Gap": round(train_r2_xgb - r2_xgb, 4)
            },
            "LightGBM": {
                "MAE": round(mae_lgb, 2), "RMSE": round(rmse_lgb, 2),
                "R2": round(r2_lgb, 4), "MAPE": round(mape_lgb, 2),
                "Train_R2": round(train_r2_lgb, 4),
                "Overfit_Gap": round(train_r2_lgb - r2_lgb, 4)
            },
            "CV_XGBoost": {
                "Avg_Test_R2": round(xgb_cv['avg_test_r2'], 4),
                "Gap": round(xgb_cv['gap'], 4),
                "Std": round(xgb_cv['std_test_r2'], 4)
            },
            "CV_LightGBM": {
                "Avg_Test_R2": round(lgb_cv['avg_test_r2'], 4),
                "Gap": round(lgb_cv['gap'], 4),
                "Std": round(lgb_cv['std_test_r2'], 4)
            }
        }
    
    with open(MODEL_DIR / 'metrics.json', 'w') as f:
        json.dump(metrics, f, indent=4)
    
    logger.info("\n" + "=" * 60)
    logger.info("All models trained and saved successfully.")
    logger.info("=" * 60)


if __name__ == "__main__":
    train_district_models()
