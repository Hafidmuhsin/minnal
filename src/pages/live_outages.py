"""
Page 8: Live Outages — Weather-based outage predictions + KSEB news.
OPTIMIZED: Uses batch weather + cached statewide scan.
"""
import streamlit as st
import pandas as pd
import datetime
import requests
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES, DISTRICT_COORDS, get_live_weather, get_all_districts_weather
from src.scoring_engine import calculate_grid_health_score, get_risk_status

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None


@st.cache_data(ttl=300)
def fetch_kseb_outage_info():
    """Fetch KSEB outage data & news. Cached 5 minutes."""
    outages = []
    try:
        url = "https://www.kseb.in/"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200 and BeautifulSoup:
            soup = BeautifulSoup(res.text, 'html.parser')
            notices = soup.find_all(['div', 'marquee', 'span'], class_=lambda c: c and any(
                x in str(c).lower() for x in ['notice', 'alert', 'news', 'scroll', 'ticker']
            ))
            for notice in notices[:5]:
                text = notice.get_text(strip=True)
                if text and len(text) > 10:
                    outages.append({
                        'source': 'KSEB Official', 'message': text[:200],
                        'type': 'official',
                        'timestamp': datetime.datetime.now().strftime('%I:%M %p')
                    })
    except Exception:
        pass

    try:
        rss_url = "https://news.google.com/rss/search?q=KSEB+Kerala+power+outage&hl=en-IN&gl=IN&ceid=IN:en"
        res = requests.get(rss_url, timeout=10, headers={'User-Agent': 'MinnalFlow/1.0'})
        if res.status_code == 200 and BeautifulSoup:
            soup = BeautifulSoup(res.text, 'xml')
            items = soup.find_all('item')
            for item in items[:8]:
                title = item.find('title')
                pub_date = item.find('pubDate')
                link = item.find('link')
                if title:
                    outages.append({
                        'source': 'Google News',
                        'message': title.get_text(strip=True),
                        'type': 'news',
                        'timestamp': pub_date.get_text(strip=True)[:25] if pub_date else 'Recent',
                        'link': link.get_text(strip=True) if link else '#'
                    })
    except Exception:
        pass
    return outages


def _generate_alerts_from_weather(district, weather_data, load_data):
    """Generate alerts from pre-fetched weather data (no API call)."""
    alerts = []
    base_cap = DISTRICT_CAPACITIES.get(district, 500)
    curr_load = load_data.get('load_mw', base_cap * 0.6)
    load_pct = int((curr_load / base_cap) * 100)

    rain = weather_data.get('rainfall', 0)
    wind = weather_data.get('wind_speed', 0)
    temp = weather_data.get('temperature', 28)

    now_str = datetime.datetime.now().strftime('%I:%M %p')

    if rain > 20:
        alerts.append({'severity': 'CRITICAL', 'district': district,
                       'message': f"Heavy rainfall ({rain:.1f}mm/hr) may cause waterlogging near substations.",
                       'time': now_str, 'type': 'weather'})
    elif rain > 10:
        alerts.append({'severity': 'WARNING', 'district': district,
                       'message': f"Moderate rainfall ({rain:.1f}mm/hr). Monitor substation areas.",
                       'time': now_str, 'type': 'weather'})

    if wind > 40:
        alerts.append({'severity': 'CRITICAL', 'district': district,
                       'message': f"Dangerous wind ({wind:.1f}km/h). High risk of tree-fall on 11kV lines.",
                       'time': now_str, 'type': 'weather'})
    elif wind > 25:
        alerts.append({'severity': 'WARNING', 'district': district,
                       'message': f"High wind ({wind:.1f}km/h). Inspect exposed transmission corridors.",
                       'time': now_str, 'type': 'weather'})

    if load_pct > 95:
        alerts.append({'severity': 'CRITICAL', 'district': district,
                       'message': f"Grid at {load_pct}% capacity. Load shedding imminent.",
                       'time': now_str, 'type': 'load'})
    elif load_pct > 80:
        alerts.append({'severity': 'WARNING', 'district': district,
                       'message': f"Grid at {load_pct}% capacity. Approaching stress threshold.",
                       'time': now_str, 'type': 'load'})

    if temp > 37:
        alerts.append({'severity': 'WARNING', 'district': district,
                       'message': f"Heatwave ({temp:.1f}°C). Expect AC-driven demand surge.",
                       'time': now_str, 'type': 'weather'})

    if not alerts:
        alerts.append({'severity': 'OK', 'district': district,
                       'message': f"Grid operating normally in {district}.",
                       'time': now_str, 'type': 'status'})
    return alerts


def render(lang, t, district, df):
    st.title("📰 Live Outage Monitor")
    st.markdown(f"**Real-time outage intelligence for {district} — powered by weather analysis & KSEB data.**")

    now = datetime.datetime.now()

    # Pre-fetch ALL weather in one batch call (cached)
    all_weather = get_all_districts_weather()

    # Pre-compute latest load for all districts (fast pandas op)
    latest_loads = {}
    for dist in DISTRICT_CAPACITIES:
        df_d = df[df['district'] == dist]
        if len(df_d) > 0:
            row = df_d.iloc[-1]
            latest_loads[dist] = {'load_mw': row['load_mw'], 'rainfall': row['rainfall'],
                                  'wind_speed': row['wind_speed'], 'temperature': row['temperature']}
        else:
            latest_loads[dist] = {'load_mw': DISTRICT_CAPACITIES[dist] * 0.6}

    # Alerts for selected district
    st.markdown("---")
    st.subheader(f"⚡ Grid Alerts for {district}")

    weather = all_weather.get(district) or latest_loads.get(district, {})
    alerts = _generate_alerts_from_weather(district, weather, latest_loads.get(district, {}))

    for alert in alerts:
        if alert['severity'] == 'CRITICAL':
            st.markdown(f'<div class="advice-error" style="border-width:2px;"><strong style="color:#ffb4ab;">🔴 CRITICAL — {alert["time"]}</strong><br/>{alert["message"]}</div>', unsafe_allow_html=True)
        elif alert['severity'] == 'WARNING':
            st.markdown(f'<div class="advice-error" style="border-color: #F59E0B; background: rgba(245,158,11,0.1); color: #fcd34d;"><strong>🟡 WARNING — {alert["time"]}</strong><br/>{alert["message"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="advice-safe"><strong>🟢 ALL CLEAR — {alert["time"]}</strong><br/>{alert["message"]}</div>', unsafe_allow_html=True)

    # Statewide Scan — uses pre-fetched data (NO new API calls)
    st.markdown("---")
    st.subheader("🗺️ Statewide Alert Scan")

    all_alerts = []
    for dist in DISTRICT_CAPACITIES:
        w = all_weather.get(dist) or latest_loads.get(dist, {})
        dist_alerts = _generate_alerts_from_weather(dist, w, latest_loads.get(dist, {}))
        for a in dist_alerts:
            if a['severity'] != 'OK':
                all_alerts.append(a)

    if all_alerts:
        critical = [a for a in all_alerts if a['severity'] == 'CRITICAL']
        warnings = [a for a in all_alerts if a['severity'] == 'WARNING']

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("🔴 Critical Alerts", len(critical))
        with col2:
            st.metric("🟡 Warnings", len(warnings))
        with col3:
            safe_count = len(DISTRICT_CAPACITIES) - len(set(a['district'] for a in all_alerts))
            st.metric("🟢 All Clear", f"{safe_count} Districts")

        for alert in sorted(all_alerts, key=lambda x: 0 if x['severity'] == 'CRITICAL' else 1):
            icon = "🔴" if alert['severity'] == 'CRITICAL' else "🟡"
            st.markdown(f'<div class="glass-card" style="padding:12px; margin-bottom:8px;"><strong>{icon} {alert["district"]}</strong> — <span style="color:#c2c6d6;">{alert["message"]}</span></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="advice-safe" style="text-align:center; padding:20px;"><span style="font-size:32px;">✅</span><br/><strong>All 14 districts are operating normally.</strong></div>', unsafe_allow_html=True)

    # News Feed (cached)
    st.markdown("---")
    st.subheader("📰 KSEB & Power News Feed")

    outage_info = fetch_kseb_outage_info()
    if outage_info:
        for item in outage_info:
            icon = "🏛️" if item['type'] == 'official' else "📰"
            link_html = f" <a href='{item.get('link', '#')}' target='_blank' style='color:#adc6ff;'>Read →</a>" if item.get('link') else ""
            st.markdown(f'<div class="glass-card" style="padding:12px; margin-bottom:8px;"><strong>{icon} {item["source"]}</strong> <span style="color:#888; font-size:12px;">· {item["timestamp"]}</span><br/><span style="color:#dae2fd;">{item["message"]}</span>{link_html}</div>', unsafe_allow_html=True)
    else:
        st.info("📡 No live news available. Alerts above are from real-time weather analysis.")

    st.markdown("---")
    st.caption(f"Last refreshed: {now.strftime('%I:%M:%S %p')} · Data updates every 5 minutes")
    if st.button("🔄 Refresh Now"):
        st.cache_data.clear()
        st.rerun()
