"""
Shared UI components and design system for MinnalFlow.
OPTIMIZED: Data loaded once, cached globally. No iframes in sidebar.
"""
import streamlit as st
import datetime
import requests
import os
import sys
import pandas as pd

# ─────────────────────────── CONSTANTS ───────────────────────────

DISTRICT_CAPACITIES = {
    "Thiruvananthapuram": 750, "Kollam": 450, "Pathanamthitta": 250,
    "Alappuzha": 350, "Kottayam": 400, "Idukki": 200,
    "Ernakulam": 800, "Thrissur": 650, "Palakkad": 550,
    "Malappuram": 600, "Kozhikode": 600, "Wayanad": 150,
    "Kannur": 450, "Kasaragod": 300
}

DISTRICT_COORDS = {
    "Thiruvananthapuram": (8.5241, 76.9366), "Kollam": (8.8932, 76.6141),
    "Pathanamthitta": (9.2648, 76.7870), "Alappuzha": (9.4981, 76.3388),
    "Kottayam": (9.5916, 76.5222), "Idukki": (9.8500, 76.9492),
    "Ernakulam": (9.9816, 76.2999), "Thrissur": (10.5276, 76.2144),
    "Palakkad": (10.7867, 76.6548), "Malappuram": (11.0733, 76.0740),
    "Kozhikode": (11.2588, 75.7804), "Wayanad": (11.6854, 76.1320),
    "Kannur": (11.8745, 75.3704), "Kasaragod": (12.4996, 74.9869)
}

TRANSLATIONS = {
    "English": {
        "title": "⚡ MinnalFlow: AI-Powered Grid Management",
        "subtitle": "AI-Driven Infrastructure Stress Analysis for Kerala",
        "district": "Select District", "date": "Select Simulation Date",
        "score": "Grid Health Score", "status": "Current Status",
        "load": "Current Load", "weather": "Live Weather Risk",
        "forecast_chart": "24-Hour Load Forecast (MW)",
        "recommendations": "Actionable Insights",
        "shap": "Risk Drivers (SHAP Explainer)",
        "rain": "Rainfall", "wind": "Wind Speed", "temp": "Temperature"
    },
    "Malayalam": {
        "title": "⚡ മിന്നൽഫ്ലോ: AI അധിഷ്ഠിത ഗ്രിഡ് മാനേജ്മെന്റ്",
        "subtitle": "കേരളത്തിനായുള്ള AI അധിഷ്ഠിത ഇൻഫ്രാസ്ട്രക്ചർ അനാലിസിസ്",
        "district": "ജില്ല തിരഞ്ഞെടുക്കുക",
        "date": "തീയതി തിരഞ്ഞെടുക്കുക",
        "score": "ഗ്രിഡ് ഹെൽത്ത് സ്കോർ", "status": "നിലവിലെ അവസ്ഥ",
        "load": "നിലവിലെ ലോഡ്", "weather": "കാലാവസ്ഥാ അപകടസാധ്യത",
        "forecast_chart": "24-മണിക്കൂർ ലോഡ് പ്രവചനം (MW)",
        "recommendations": "നിർദ്ദേശങ്ങൾ",
        "shap": "അപകടസാധ്യതയ്ക്ക് കാരണമെന്ത്?",
        "rain": "മഴ", "wind": "കാറ്റ്", "temp": "താപനില"
    }
}

# ─────────────────── DESIGN SYSTEM CSS ───────────────────

DESIGN_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
    h1, h2, h3, h4, h5, h6 { font-family: 'Outfit', sans-serif !important; color: #adc6ff !important; }

    .stApp { background-color: #0b1326 !important; color: #dae2fd; }

    section[data-testid="stSidebar"] {
        background-color: #060e20 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    section[data-testid="stSidebar"] img { filter: invert(1) brightness(1.5); }

    iframe[title*="custom_gps"] { background-color: transparent !important; border-radius: 8px; height: 45px !important; }

    div[role="radiogroup"] > label {
        background-color: rgba(255, 255, 255, 0.05); padding: 8px 16px;
        border-radius: 8px; margin-bottom: 4px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        transition: all 0.2s ease; width: 100%;
    }
    div[role="radiogroup"] > label:hover {
        background-color: rgba(77, 142, 255, 0.1); border-color: #adc6ff;
    }

    button[kind="primary"] {
        background-color: rgba(77, 142, 255, 0.1) !important;
        border: 1px solid rgba(77, 142, 255, 0.3) !important;
        color: #adc6ff !important; border-radius: 8px !important;
        padding: 16px !important; transition: all 0.2s ease !important;
        font-weight: 600 !important;
    }
    button[kind="primary"]:hover {
        background-color: rgba(77, 142, 255, 0.2) !important;
        border-color: #adc6ff !important;
    }

    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(45, 52, 73, 0.4) 0%, rgba(23, 31, 51, 0.6) 100%) !important;
        backdrop-filter: blur(12px) !important;
        border-top: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-left: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.05) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05) !important;
        border-radius: 0.5rem; padding: 16px !important;
        transition: transform 0.2s ease;
    }
    div[data-testid="stMetric"]:hover { transform: translateY(-2px); }
    div[data-testid="stMetricValue"] {
        font-family: 'Outfit', sans-serif !important;
        font-size: 32px !important; font-weight: 600 !important; color: #dae2fd !important;
    }

    .critical-pulse { animation: pulse-glow 2s ease-in-out infinite; }
    @keyframes pulse-glow {
        0% { box-shadow: 0 0 0 0 rgba(255, 180, 171, 0.4); }
        50% { box-shadow: 0 0 15px 5px rgba(255, 180, 171, 0.2); }
        100% { box-shadow: 0 0 0 0 rgba(255, 180, 171, 0); }
    }

    .marquee { overflow: hidden; white-space: nowrap; border-left: 4px solid #ffb4ab;
        background-color: rgba(147, 0, 10, 0.2); padding: 12px; border-radius: 8px;
        color: #ffb4ab; margin-bottom: 16px; }
    .marquee-content { display: inline-block; animation: marquee 20s linear infinite; font-weight: 600; }
    @keyframes marquee { 0% { transform: translateX(100%); } 100% { transform: translateX(-100%); } }

    .advice-safe { border-left: 4px solid #4edea3; background-color: rgba(0, 165, 114, 0.1); padding: 12px; border-radius: 8px; margin-bottom: 8px; }
    .advice-error { border-left: 4px solid #ffb4ab; background-color: rgba(147, 0, 10, 0.1); padding: 12px; border-radius: 8px; margin-bottom: 8px; }

    .savings-box { background: linear-gradient(to right, #171f33, #2d3449);
        border-left: 4px solid #4edea3; border-radius: 8px; padding: 20px;
        position: relative; overflow: hidden; margin-top: 16px; }

    .glass-card { background: linear-gradient(135deg, rgba(45, 52, 73, 0.4) 0%, rgba(23, 31, 51, 0.6) 100%);
        backdrop-filter: blur(12px); border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px; padding: 20px; margin-bottom: 16px; transition: transform 0.2s ease; }
    .glass-card:hover { transform: translateY(-2px); }

    div[data-baseweb="select"] > div {
        background-color: rgba(255,255,255,0.05) !important;
        border-color: rgba(255,255,255,0.1) !important;
    }
</style>
"""

# ──────────── CACHED DATA LOADING ────────────

@st.cache_data(ttl=600)
def _load_dataset():
    """Load the CSV ONCE and cache for 10 minutes. Called only once per session."""
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from config.settings import PROCESSED_DATA_DIR
    file_path = PROCESSED_DATA_DIR / 'kerala_grid_features.csv'
    if not os.path.exists(file_path):
        return None
    return pd.read_csv(file_path, parse_dates=['timestamp'])

# ─────────────── SIDEBAR RENDERING ───────────────

def render_sidebar():
    """Renders the shared sidebar. Returns (lang, translations, district, df)."""
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    from config.settings import DISTRICTS

    st.markdown(DESIGN_CSS, unsafe_allow_html=True)

    # Logo — pure HTML, no iframe
    st.sidebar.markdown("""
    <div style="display: flex; justify-content: center; margin-bottom: 10px;">
        <svg width="70" height="70" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M50 5L20 55H45L35 95L80 40H55L65 5H50Z" fill="#10B981" stroke="white" stroke-width="2"/>
          <circle cx="50" cy="50" r="45" stroke="#10B981" stroke-width="2" stroke-dasharray="4 4"/>
        </svg>
    </div>
    <div style="text-align:center; margin-bottom: 12px;">
        <span style="font-family:'Outfit',sans-serif; font-size:18px; font-weight:700; color:#adc6ff;">MinnalFlow</span>
    </div>
    """, unsafe_allow_html=True)

    lang = st.sidebar.radio("Language / ഭാഷ", ["English", "Malayalam"], label_visibility="collapsed")
    t = TRANSLATIONS[lang]

    st.sidebar.markdown("---")

    # Page Navigation
    pages = [
        "🏠 Dashboard", "🗺️ Risk Map", "⏰ Smart Scheduler",
        "📊 Accuracy Tracker", "🌧️ Monsoon Mode",
        "💾 My Profile", "📄 PDF Reports", "📰 Live Outages"
    ]
    if "current_page" not in st.session_state:
        st.session_state.current_page = pages[0]

    selected = st.sidebar.radio("Navigate", pages,
                                index=pages.index(st.session_state.current_page),
                                label_visibility="collapsed")
    st.session_state.current_page = selected

    st.sidebar.markdown("---")

    # Location detection — lightweight, no iframes
    st.sidebar.markdown("**📍 Location**")

    if "selected_district" not in st.session_state:
        st.session_state.selected_district = "Ernakulam"

    if st.sidebar.button("📍 Fast Auto-Detect", type="primary", use_container_width=True):
        loc_data = get_user_location()
        if loc_data[0]:
            city, found_district = reverse_geocode(loc_data[0], loc_data[1])
            if found_district:
                st.session_state.selected_district = found_district

    # Custom GPS — only load if user explicitly expands
    with st.sidebar.expander("🎯 High-Precision GPS"):
        st.caption("Click to fetch exact device coordinates.")
        try:
            from custom_gps import get_gps
            loc = get_gps(key="gps_button")
            if loc and loc.get('lat') is not None:
                city, found_district = reverse_geocode(loc['lat'], loc['lon'])
                if found_district and found_district != st.session_state.selected_district:
                    st.session_state.selected_district = found_district
                    st.rerun()
        except ImportError:
            st.caption("GPS component not available.")

    st.sidebar.markdown("---")

    try:
        dist_index = list(DISTRICTS).index(st.session_state.selected_district)
    except ValueError:
        dist_index = 6

    district = st.sidebar.selectbox(t["district"], DISTRICTS, index=dist_index)
    if district != st.session_state.selected_district:
        st.session_state.selected_district = district
        st.rerun()

    # Live clock — pure text, no iframe (eliminates overhead)
    now = datetime.datetime.now()
    st.sidebar.caption(f"⏱️ {now.strftime('%a %b %d, %I:%M %p')}")

    # Load data from cache
    df = _load_dataset()
    return lang, t, district, df


# ────────── CACHED API HELPERS ──────────

@st.cache_data(ttl=1800)
def get_user_location():
    try:
        res = requests.get('https://get.geojs.io/v1/ip/geo.json', timeout=5)
        if res.status_code == 200:
            data = res.json()
            return float(data['latitude']), float(data['longitude']), data.get('city', 'Unknown')
    except Exception:
        pass
    return None, None, None

@st.cache_data(ttl=1800)
def get_live_weather(district, user_lat=None, user_lon=None):
    if user_lat is not None and user_lon is not None:
        lat, lon = user_lat, user_lon
    else:
        if district not in DISTRICT_COORDS:
            return None
        lat, lon = DISTRICT_COORDS[district]
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,rain,wind_speed_10m&timezone=Asia%2FKolkata"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            curr = data.get('current', {})
            return {
                'temperature': curr.get('temperature_2m', 28.0),
                'rainfall': curr.get('rain', 0.0),
                'wind_speed': curr.get('wind_speed_10m', 5.0)
            }
    except Exception:
        pass
    return None

@st.cache_data(ttl=3600)
def reverse_geocode(lat, lon):
    try:
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"
        headers = {'User-Agent': 'MonsoonSmartApp/1.0'}
        res = requests.get(url, headers=headers, timeout=5)
        if res.status_code == 200:
            data = res.json()
            addr = data.get('address', {})
            city = addr.get('city') or addr.get('town') or addr.get('village') or 'Unknown Location'
            district_raw = addr.get('state_district', '') or addr.get('county', '')
            mapped_district = None
            for d in DISTRICT_COORDS.keys():
                if d.lower() in district_raw.lower() or d.lower() in city.lower():
                    mapped_district = d
                    break
            return city, mapped_district
    except Exception:
        pass
    return "Unknown", None

@st.cache_data(ttl=1800)
def get_all_districts_weather():
    """Batch-fetch weather for ALL 14 districts in a single call using Open-Meteo's multi-location API."""
    lats = ",".join(str(c[0]) for c in DISTRICT_COORDS.values())
    lons = ",".join(str(c[1]) for c in DISTRICT_COORDS.values())
    url = (f"https://api.open-meteo.com/v1/forecast?"
           f"latitude={lats}&longitude={lons}"
           f"&current=temperature_2m,rain,wind_speed_10m&timezone=Asia%2FKolkata")
    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            data = response.json()
            results = {}
            districts = list(DISTRICT_COORDS.keys())
            # Open-Meteo returns a list when given multiple locations
            if isinstance(data, list):
                for i, dist in enumerate(districts):
                    curr = data[i].get('current', {})
                    results[dist] = {
                        'temperature': curr.get('temperature_2m', 28.0),
                        'rainfall': curr.get('rain', 0.0),
                        'wind_speed': curr.get('wind_speed_10m', 5.0)
                    }
            else:
                # Single result fallback
                curr = data.get('current', {})
                results[districts[0]] = {
                    'temperature': curr.get('temperature_2m', 28.0),
                    'rainfall': curr.get('rain', 0.0),
                    'wind_speed': curr.get('wind_speed_10m', 5.0)
                }
            return results
    except Exception:
        pass
    return {}

@st.cache_data(ttl=1800)
def get_extended_weather(district):
    """Fetch 7-day hourly forecast for a district from Open-Meteo."""
    if district not in DISTRICT_COORDS:
        return None
    lat, lon = DISTRICT_COORDS[district]
    url = (f"https://api.open-meteo.com/v1/forecast?"
           f"latitude={lat}&longitude={lon}"
           f"&hourly=temperature_2m,rain,wind_speed_10m,relative_humidity_2m"
           f"&timezone=Asia%2FKolkata&forecast_days=7")
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None
