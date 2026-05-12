<p align="center">
  <svg width="100" height="100" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M50 5L20 55H45L35 95L80 40H55L65 5H50Z" fill="#10B981" stroke="white" stroke-width="2"/>
    <circle cx="50" cy="50" r="45" stroke="#10B981" stroke-width="2" stroke-dasharray="4 4"/>
  </svg>
</p>

<h1 align="center">⚡ MinnalFlow</h1>
<p align="center"><strong>AI-Powered Grid Management & Load Forecasting for Kerala</strong></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Streamlit-1.32-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/XGBoost-2.0-green?logo=xgboost" alt="XGBoost">
  <img src="https://img.shields.io/badge/LightGBM-4.3-blue" alt="LightGBM">
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
  <img src="https://img.shields.io/badge/Districts-14-teal" alt="Districts">
</p>

<p align="center">
  Real-time load forecasting · SHAP explainability · Interactive risk maps · Smart appliance scheduling<br/>
  Live weather integration · Persistent user profiles · PDF dispatch reports · Outage monitoring
</p>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Installation](#-installation)
- [Usage](#-usage)
- [Data Pipeline](#-data-pipeline)
- [Machine Learning Models](#-machine-learning-models)
- [Pages & Modules](#-pages--modules)
- [API Integrations](#-api-integrations)
- [Design System](#-design-system)
- [Performance Optimizations](#-performance-optimizations)
- [Model Validation](#-model-validation)
- [Configuration](#%EF%B8%8F-configuration)
- [Roadmap](#-roadmap)
- [License](#-license)

---

## 🌟 Overview

**MinnalFlow** (Malayalam: മിന്നൽ = Lightning) is an AI-powered electricity grid management dashboard built for Kerala's 14 districts. It forecasts power demand, assesses infrastructure risk during monsoon conditions, and provides actionable consumer recommendations — all powered by live weather telemetry from Open-Meteo and XGBoost/LightGBM machine learning models.

The system is designed to simulate what a production-grade KSEB (Kerala State Electricity Board) dispatch console would look like — combining real-time weather data, predictive load modeling, SHAP-based model explainability, and consumer-facing energy savings advice into a single, cohesive interface.

### Who is this for?

| User | Use Case |
|------|----------|
| **Grid Operators** | Real-time district-level load monitoring, outage risk assessment |
| **Consumers** | Smart appliance scheduling, electricity cost optimization |
| **Researchers** | ML model benchmarking, SHAP explainability, time-series forecasting |
| **Students** | End-to-end ML project reference with data pipeline, training, deployment |

---

## 🚀 Key Features

### 🤖 Machine Learning
- **Dual-model forecasting** — XGBoost + LightGBM trained per-district (28 models total)
- **16-feature pipeline** — weather, temporal, lag, and rolling rainfall features
- **SHAP explainability** — TreeExplainer shows exactly which factors drive each prediction
- **Walk-forward cross-validation** — 3-fold temporal CV prevents overfitting
- **Regularized training** — L1/L2 penalties, subsampling, early stopping

### 🌦️ Live Data Integration
- **Open-Meteo API** — real-time temperature, rainfall, and wind for all 14 districts
- **Batch weather fetching** — single API call for all districts (not 14 sequential calls)
- **GeoJS IP geolocation** — auto-detect user's nearest district
- **OpenStreetMap Nominatim** — reverse geocoding for GPS coordinates
- **Google News RSS** — live KSEB outage news feed

### 📊 Dashboard Features
- **Grid Health Score** — composite 0-100 score combining load, weather, and infrastructure stress
- **Interactive Kerala risk map** — Mapbox scatter plot with color-coded district markers
- **Smart appliance scheduler** — finds the cheapest + safest hour for heavy appliances
- **Monsoon mode** — transformer failure risk gauge with 7-day weather forecast
- **PDF dispatch reports** — downloadable professional grid reports via fpdf2
- **SQLite user profiles** — persistent appliance inventory and energy savings tracking

### 🎨 Design
- **Deep Dark glassmorphic UI** — `#0b1326` base with frosted-glass metric cards
- **Bilingual support** — English + Malayalam (മലയാളം)
- **Zero-lag navigation** — aggressive caching eliminates all loading screens
- **Custom CSS design system** — consistent styling via shared `DESIGN_CSS` module

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     STREAMLIT UI                         │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌──────────────┐  │
│  │Dashboard│ │Risk Map │ │Scheduler│ │ 5 more pages │  │
│  └────┬────┘ └────┬────┘ └────┬────┘ └──────┬───────┘  │
│       └───────────┴───────────┴──────────────┘          │
│                        │                                 │
│              ┌─────────▼──────────┐                      │
│              │   shared_ui.py     │  ← Design system,    │
│              │   (CSS + sidebar)  │    caching, routing   │
│              └─────────┬──────────┘                      │
├────────────────────────┼────────────────────────────────┤
│              ┌─────────▼──────────┐                      │
│              │   prediction.py    │  ← @st.cache_resource │
│              │  (XGBoost + SHAP)  │    models in RAM      │
│              └─────────┬──────────┘                      │
│     ┌──────────────────┼──────────────────┐              │
│     ▼                  ▼                  ▼              │
│ ┌────────┐     ┌──────────────┐    ┌───────────┐        │
│ │Scoring │     │Recommendations│   │ Open-Meteo │        │
│ │Engine  │     │   Engine     │    │  Live API  │        │
│ └────────┘     └──────────────┘    └───────────┘        │
├─────────────────────────────────────────────────────────┤
│                    DATA LAYER                            │
│  ┌──────────┐  ┌───────────┐  ┌──────────────────────┐  │
│  │ CSV Data │  │  SQLite   │  │  Trained Models      │  │
│  │(features)│  │(profiles) │  │  (.joblib × 28)      │  │
│  └──────────┘  └───────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | Streamlit 1.32 | Multi-page dashboard UI |
| **ML Models** | XGBoost 2.0, LightGBM 4.3 | Load demand forecasting |
| **Explainability** | SHAP 0.45 | Feature importance visualization |
| **Visualization** | Plotly 5.20 | Charts, maps, gauges |
| **Weather API** | Open-Meteo (free) | Real-time weather telemetry |
| **Geolocation** | GeoJS + Nominatim | IP-based + GPS location |
| **Database** | SQLite 3 | User profiles, appliance tracking |
| **PDF Export** | fpdf2 | Dispatch report generation |
| **News Scraping** | BeautifulSoup4 + lxml | KSEB outage news feed |
| **Data Processing** | Pandas, NumPy, scikit-learn | Feature engineering pipeline |

---

## 📁 Project Structure

```
Monsoon-Smart/
├── app.py                          # Main entry — page router
├── requirements.txt                # Python dependencies
├── README.md                       # This file
│
├── config/
│   └── settings.py                 # Districts, paths, feature sets, model params
│
├── src/
│   ├── data_collection.py          # Synthetic data generation (realistic v2)
│   ├── preprocessing.py            # Data cleaning & sorting
│   ├── feature_engineering.py      # Lag, rolling, temporal feature creation
│   ├── train_model.py              # Walk-forward CV + regularized training
│   ├── prediction.py               # Cached model loading + SHAP
│   ├── scoring_engine.py           # Grid Health Score calculator
│   ├── recommendations.py          # Consumer advice + KSEB tariff logic
│   ├── shared_ui.py                # Design system CSS, sidebar, API helpers
│   ├── utils.py                    # Logger, model save/load utilities
│   │
│   └── pages/
│       ├── dashboard.py            # 🏠 Main grid overview
│       ├── risk_map.py             # 🗺️ Interactive Kerala map
│       ├── smart_scheduler.py      # ⏰ Appliance cost optimizer
│       ├── accuracy_tracker.py     # 📊 Model performance metrics
│       ├── monsoon_mode.py         # 🌧️ Weather risk correlator
│       ├── my_profile.py           # 💾 SQLite user profiles
│       ├── pdf_reports.py          # 📄 PDF report generator
│       └── live_outages.py         # 📰 Outage monitoring
│
├── data/
│   ├── raw/                        # Generated hourly grid data
│   │   └── kerala_grid_data.csv
│   ├── processed/                  # Feature-engineered data
│   │   └── kerala_grid_features.csv
│   └── user_profile.db            # SQLite database (auto-created)
│
├── models/
│   └── trained_models/
│       ├── xgb_model_{district}.joblib   # 14 XGBoost models
│       ├── lgb_model_{district}.joblib   # 14 LightGBM models
│       └── metrics.json                  # Training metrics + CV results
│
├── custom_gps/                     # Optional: browser GPS component
├── assets/                         # Static assets
└── notebooks/                      # Jupyter exploration notebooks
```

---

## 💻 Installation

### Prerequisites
- Python 3.10+ (tested on 3.12)
- pip or uv package manager
- ~500MB disk space for models + data

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/Hafidmuhsin/minnal.git
cd minnal

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the data pipeline (generates data → features → trains models)
python src/data_collection.py
python src/feature_engineering.py
python src/train_model.py

# 5. Launch the dashboard
streamlit run app.py
```

### requirements.txt

```
pandas==2.2.1
numpy==1.26.4
scikit-learn==1.4.1.post1
xgboost==2.0.3
lightgbm==4.3.0
plotly==5.20.0
requests==2.31.0
streamlit==1.32.2
shap==0.45.0
joblib==1.3.2
fpdf2>=2.8.0
beautifulsoup4>=4.12.0
lxml>=5.0.0
```

---

## 🚀 Usage

### Quick Start
```bash
streamlit run app.py
```
The app will open at `http://localhost:8501`. Use the sidebar to navigate between 8 pages.

### Retraining Models
If you modify the data generation or want to retrain:
```bash
python src/data_collection.py       # Step 1: Generate data
python src/feature_engineering.py   # Step 2: Create features
python src/train_model.py           # Step 3: Train + validate
```

### Changing District
Use the sidebar dropdown or click **📍 Fast Auto-Detect** to auto-detect your location via IP geolocation.

---

## 🔄 Data Pipeline

```
data_collection.py → preprocessing.py → feature_engineering.py → train_model.py
       │                    │                     │                      │
  Generate hourly      Clean & sort         Create 16 features    Train 28 models
  weather + load       handle NaN           (lag, rolling, etc)   (XGB + LGB × 14)
  for 14 districts     forward-fill         Drop NaN rows         Walk-forward CV
```

### Synthetic Data Generation (v2)

The data generator creates **realistic** hourly grid data for all 14 Kerala districts from 2022–2026:

| Component | Implementation |
|-----------|---------------|
| **Temperature** | Seasonal (monsoon dip, summer peak) + diurnal cycle + 1.5°C noise |
| **Rainfall** | 40% probability during monsoon (Jun–Sep), 5% otherwise, exponential distribution |
| **Wind** | Monsoon-elevated base + 4 km/h noise, clipped 0–80 |
| **Load Demand** | Base capacity × growth × daily Gaussian profile + temp/rain/weekend effects |
| **Noise** | 8–12% auto-correlated (random walk + white noise), district-specific profiles |
| **Events** | 0.3% random spikes for festivals, industrial surges |
| **Growth** | 1.5% year-over-year CAGR (matches real Kerala data) |

### Feature Engineering (16 features)

| Category | Features | Description |
|----------|----------|-------------|
| **Weather** | `temperature`, `humidity`, `rainfall`, `wind_speed` | Direct weather measurements |
| **Temporal** | `hour`, `day_of_week`, `month`, `is_weekend`, `is_monsoon`, `is_festival` | Calendar features |
| **Lag** | `load_lag_1h`, `load_lag_24h`, `load_lag_168h` | Load from 1hr, 1day, 1week ago |
| **Rolling** | `rainfall_rolling_6h`, `rainfall_rolling_12h`, `rainfall_rolling_24h` | Moving avg rainfall intensity |

---

## 🤖 Machine Learning Models

### Model Configuration

| Parameter | XGBoost | LightGBM |
|-----------|---------|----------|
| Trees | 500 | 500 |
| Learning Rate | 0.03 | 0.03 |
| Max Depth | 5 | 5 |
| Subsample | 0.8 | 0.8 |
| Col Sample | 0.8 | 0.8 |
| L1 (alpha) | 0.1 | 0.1 |
| L2 (lambda) | 1.0 | 1.0 |
| Min Child | 10 (weight) | 20 (samples) |

### Validation Strategy

**Walk-Forward Cross-Validation (3-fold):**
```
Fold 1: Train [----] Test [--]
Fold 2: Train [------] Test [--]
Fold 3: Train [--------] Test [--]
```
Each fold trains on all data up to `fold_start`, tests on the next chunk. This mimics real-world deployment where you only have past data to predict the future.

### Model Performance (Test Set)

| District | R² | MAPE | MAE (MW) | Train/Test Gap |
|----------|-----|------|----------|----------------|
| Pathanamthitta | 0.882 | 4.38% | 13.0 | 0.019 |
| Kasaragod | 0.875 | 4.41% | 15.9 | 0.025 |
| Malappuram | 0.856 | 4.87% | 34.7 | 0.022 |
| Kollam | 0.851 | 4.91% | 26.3 | 0.029 |
| Kannur | 0.851 | 4.91% | 26.3 | 0.029 |
| Kottayam | 0.849 | 4.99% | 24.0 | 0.032 |
| Palakkad | 0.849 | 4.99% | 32.9 | 0.031 |
| Wayanad | 0.837 | 5.47% | 9.8 | 0.025 |
| Idukki | 0.833 | 5.46% | 13.0 | 0.030 |
| Thrissur | 0.823 | 5.53% | 43.0 | 0.034 |
| Kozhikode | 0.798 | 6.04% | 43.1 | 0.032 |
| Thiruvananthapuram | 0.792 | 6.06% | 54.0 | 0.041 |
| Ernakulam | 0.747 | 7.16% | 67.6 | 0.037 |

> **Note:** MAPE < 10% is considered excellent for energy load forecasting. All districts achieve this threshold. Urban districts (Ernakulam, Thiruvananthapuram) have higher error due to greater demand volatility — this is expected.

### Feature Importance (XGBoost — Ernakulam)

```
load_lag_1h       ████████████████████████  44.9%
hour              ██████████               15.1%
temperature       ████████                 11.4%
rainfall          █████                     7.7%
is_weekend        ███                       4.9%
load_lag_168h     ███                       4.5%
day_of_week       ██                        3.7%
load_lag_24h      ██                        3.0%
month             █                         1.5%
humidity          █                         1.2%
```

---

## 📄 Pages & Modules

### 🏠 Dashboard (`dashboard.py`)
The main overview page. Shows:
- **Grid Health Score** with color-coded status (Stable/Moderate/Risky/Critical)
- **Real-time metrics** — demand %, weather, electricity rate
- **Scrolling marquee** — alerts for critical/risky conditions
- **Consumer advice** — safe/unsafe appliances, savings tips
- **KSEB tariff optimization** — current rate vs best rate comparison
- **Advanced analytics** (expandable) — 24-hour forecast chart + SHAP waterfall

### 🗺️ Risk Map (`risk_map.py`)
Interactive Mapbox scatter map of all 14 Kerala districts:
- Color-coded markers (green=stable, yellow=moderate, red=risky, dark red=critical)
- Hover tooltips with score, load %, weather conditions
- Summary row with district counts per status
- Sortable data table with all district details
- **Powered by batch weather API** — 1 call for all 14 districts

### ⏰ Smart Scheduler (`smart_scheduler.py`)
Finds the cheapest and safest time to run heavy appliances:
- 8 built-in appliances (AC, washing machine, water heater, etc.)
- Combines XGBoost predictions + real KSEB Time-of-Use tariffs
- Shows cost at each hour, grid status, and optimal window
- Tariff tiers: Peak ₹7.20/unit (6–10 PM) · Normal ₹6.00 · Off-Peak ₹5.40

### 📊 Accuracy Tracker (`accuracy_tracker.py`)
Model performance visualization:
- Actual vs Predicted load overlay chart
- MAE, RMSE, MAPE, R² metrics
- Letter grade (A+ to D) based on MAPE thresholds
- Error distribution histogram
- Configurable date range

### 🌧️ Monsoon Mode (`monsoon_mode.py`)
Weather-specific infrastructure risk assessment:
- Transformer Failure Risk gauge (0–100%)
- Risk factor breakdown (rainfall, wind, load contributions)
- 7-day hourly weather forecast from Open-Meteo
- Monsoon/non-monsoon conditional alerts

### 💾 My Profile (`my_profile.py`)
Persistent user data via SQLite:
- User profile (name, home district, household size)
- Appliance inventory manager (add/remove/edit)
- Energy consumption estimator
- Monthly cost calculator
- Savings log tracker

### 📄 PDF Reports (`pdf_reports.py`)
Downloadable professional dispatch reports:
- District overview, weather conditions, recommendations
- Hourly data tables (24-Hour Forecast mode)
- KSEB tariff information (Full Comprehensive mode)
- Generated via fpdf2 with custom header/footer

### 📰 Live Outages (`live_outages.py`)
Real-time outage monitoring:
- Weather-based alert generation for selected district
- Statewide scan across all 14 districts
- KSEB official website scraping (graceful fallback)
- Google News RSS feed for power outage news
- Auto-refresh with cache invalidation

---

## 🌐 API Integrations

| API | Endpoint | Purpose | Cache TTL |
|-----|----------|---------|-----------|
| **Open-Meteo Current** | `api.open-meteo.com/v1/forecast?current=...` | Real-time weather | 30 min |
| **Open-Meteo Hourly** | `api.open-meteo.com/v1/forecast?hourly=...` | 7-day forecast | 30 min |
| **Open-Meteo Batch** | Multi-lat/lon in single call | All 14 districts | 30 min |
| **GeoJS** | `get.geojs.io/v1/ip/geo.json` | IP geolocation | 30 min |
| **Nominatim** | `nominatim.openstreetmap.org/reverse` | Reverse geocoding | 60 min |
| **KSEB** | `kseb.in` | Official notices | 5 min |
| **Google News RSS** | `news.google.com/rss/search?q=KSEB` | Power outage news | 5 min |

> All APIs are **free, no API key required**. Rate limiting is handled via `@st.cache_data` with appropriate TTLs.

---

## 🎨 Design System

### Color Palette

| Token | Hex | Usage |
|-------|-----|-------|
| Background | `#0b1326` | Main app background |
| Sidebar | `#060e20` | Sidebar panel |
| Text Primary | `#dae2fd` | Body text |
| Text Heading | `#adc6ff` | All headings |
| Accent Green | `#10B981` / `#4edea3` | Stable status, safe actions |
| Accent Amber | `#F59E0B` / `#ffb95f` | Moderate warnings |
| Accent Red | `#EF4444` / `#ffb4ab` | Critical alerts |
| Accent Dark Red | `#991B1B` | Critical status |

### Typography
- **Headings:** Outfit (Google Fonts) — weights 300–700
- **Body:** Inter (Google Fonts) — weights 400–600
- **Metrics:** Outfit 32px semibold

### Components
- **Glass Cards** — `backdrop-filter: blur(12px)` with gradient borders
- **Metric Cards** — hover lift animation (`translateY(-2px)`)
- **Marquee Alerts** — CSS-animated scrolling banner for critical status
- **Radio Navigation** — custom-styled sidebar with hover effects
- **Status Badges** — color-coded with pulse animation for critical

---

## ⚡ Performance Optimizations

| Optimization | Before | After | Speedup |
|---|---|---|---|
| CSV loading | `pd.read_csv()` every rerun | `@st.cache_data(ttl=600)` | ~50× |
| Model loading | `joblib.load()` per prediction | `@st.cache_resource` (RAM) | ~100× |
| SHAP explainer | `TreeExplainer()` every render | `@st.cache_resource` (RAM) | ~200× |
| Risk Map weather | 14 sequential API calls | 1 batch API call | 14× |
| Live Outages scan | 14 sequential API calls | Pre-fetched batch data | 14× |
| Accuracy Tracker | Model re-loaded in loop | Cached prediction results | ~10× |
| Sidebar clock | `components.html()` iframe | Pure `st.caption()` text | Eliminates overhead |

---

## 🔬 Model Validation

The training pipeline includes built-in overfitting detection:

```python
# Walk-forward CV automatically flags issues
if cv['gap'] > 0.05:
    logger.warning(f"⚠️ {name} may be OVERFITTING (gap={cv['gap']:.4f})")
elif cv['avg_test_r2'] < 0.7:
    logger.warning(f"⚠️ {name} may be UNDERFITTING (test R²={cv['avg_test_r2']:.4f})")
else:
    logger.info(f"✅ {name} looks healthy")
```

The `metrics.json` file stores per-district:
- Test MAE, RMSE, R², MAPE
- Train R² and Overfit Gap
- Cross-validation average R², gap, and standard deviation

---

## ⚙️ Configuration

All configuration is centralized in `config/settings.py`:

```python
# Districts
DISTRICTS = ["Thiruvananthapuram", "Kollam", ..., "Kasaragod"]  # 14 total

# Feature Sets
WEATHER_FEATURES = ["temperature", "humidity", "rainfall", "wind_speed"]
TEMPORAL_FEATURES = ["hour", "day_of_week", "month", "is_weekend", "is_monsoon", "is_festival"]
LAG_FEATURES = ["load_lag_1h", "load_lag_24h", "load_lag_168h"]
ROLLING_FEATURES = ["rainfall_rolling_6h", "rainfall_rolling_12h", "rainfall_rolling_24h"]

# Target
TARGET_COL = "load_mw"
```

### Grid Health Score Formula

```
Score = 100 - Load_Penalty - Weather_Penalty

Load Penalty:
  > 120% capacity → -30
  > 100% capacity → -15
  > 80% capacity  → -5

Weather Penalty (max 40):
  Rain > 20mm     → -15
  Rain > 5mm      → -5
  Wind > 40km/h   → -20
  Wind > 20km/h   → -5
  Temp > 35°C     → -10
```

### Risk Status Thresholds

| Score | Status | Color |
|-------|--------|-------|
| 80–100 | Stable | 🟢 Green |
| 60–79 | Moderate | 🟡 Amber |
| 40–59 | Risky | 🟠 Orange |
| 0–39 | Critical | 🔴 Red |

---

## 🗺️ Roadmap

- [ ] **Real KSEB data integration** — replace synthetic data with actual SCADA/metering feeds
- [ ] **Multi-user auth** — Supabase/PostgreSQL for cloud deployment
- [ ] **Push notifications** — browser alerts for critical grid events
- [ ] **Solar/wind integration** — renewable energy contribution tracking
- [ ] **Load shedding predictor** — binary classifier for outage probability
- [ ] **Mobile PWA** — installable progressive web app version
- [ ] **KSEB API integration** — direct feed from electricity board systems

---

## 📜 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ⚡ for Kerala's power grid resilience<br/>
  <strong>MinnalFlow</strong> — Because every watt matters during monsoon season.
</p>
