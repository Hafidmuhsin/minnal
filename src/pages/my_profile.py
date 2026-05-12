"""
Page 6: My Profile — Persistent user profile with appliance tracking & savings history.
Uses SQLite for real local data persistence.
"""
import streamlit as st
import pandas as pd
import sqlite3
import datetime
import os, sys
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES
from src.recommendations import calculate_savings

DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'user_profile.db')

# ── Database Setup ──
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS user_profile (
        id INTEGER PRIMARY KEY,
        name TEXT DEFAULT 'User',
        district TEXT DEFAULT 'Ernakulam',
        household_size INTEGER DEFAULT 4,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS appliances (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        wattage INTEGER NOT NULL,
        daily_hours REAL DEFAULT 1.0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS savings_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        district TEXT,
        amount_saved REAL DEFAULT 0,
        kwh_saved REAL DEFAULT 0,
        tip_followed TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    # Ensure at least one profile exists
    c.execute("SELECT COUNT(*) FROM user_profile")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO user_profile (id, name, district) VALUES (1, 'User', 'Ernakulam')")
    conn.commit()
    conn.close()

def get_profile():
    conn = sqlite3.connect(DB_PATH)
    profile = pd.read_sql("SELECT * FROM user_profile WHERE id=1", conn).iloc[0]
    conn.close()
    return profile

def update_profile(name, district, household_size):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE user_profile SET name=?, district=?, household_size=? WHERE id=1",
                 (name, district, household_size))
    conn.commit()
    conn.close()

def get_appliances():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM appliances ORDER BY created_at DESC", conn)
    conn.close()
    return df

def add_appliance(name, wattage, daily_hours):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO appliances (name, wattage, daily_hours) VALUES (?, ?, ?)",
                 (name, wattage, daily_hours))
    conn.commit()
    conn.close()

def delete_appliance(app_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM appliances WHERE id=?", (app_id,))
    conn.commit()
    conn.close()

def log_savings(district, amount, kwh, tip):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT INTO savings_log (date, district, amount_saved, kwh_saved, tip_followed) VALUES (?, ?, ?, ?, ?)",
                 (datetime.date.today().isoformat(), district, amount, kwh, tip))
    conn.commit()
    conn.close()

def get_savings_history():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM savings_log ORDER BY date DESC LIMIT 30", conn)
    conn.close()
    return df


def render(lang, t, district, df):
    st.title("💾 My Profile & Energy Tracker")

    init_db()
    profile = get_profile()

    # ── Profile Section ──
    st.subheader("👤 Your Profile")
    col1, col2, col3 = st.columns(3)
    with col1:
        name = st.text_input("Your Name", value=profile['name'])
    with col2:
        from config.settings import DISTRICTS
        try:
            idx = DISTRICTS.index(profile['district'])
        except ValueError:
            idx = 6
        prof_district = st.selectbox("Home District", DISTRICTS, index=idx)
    with col3:
        household = st.number_input("Household Size", min_value=1, max_value=20, value=int(profile['household_size']))

    if st.button("💾 Save Profile", type="primary"):
        update_profile(name, prof_district, household)
        st.success("Profile saved!")

    st.markdown("---")

    # ── Appliance Manager ──
    st.subheader("🔌 My Appliances")
    st.markdown("Track your home appliances to get personalized energy usage & cost estimates.")

    appliances = get_appliances()

    # Add new appliance
    with st.expander("➕ Add New Appliance"):
        col_a1, col_a2, col_a3 = st.columns(3)
        with col_a1:
            app_name = st.text_input("Appliance Name", placeholder="e.g., Water Heater")
        with col_a2:
            app_watt = st.number_input("Wattage (W)", min_value=10, max_value=10000, value=1000)
        with col_a3:
            app_hours = st.number_input("Daily Usage (hours)", min_value=0.1, max_value=24.0, value=1.0, step=0.5)
        if st.button("Add Appliance"):
            if app_name.strip():
                add_appliance(app_name.strip(), app_watt, app_hours)
                st.success(f"Added {app_name}!")
                st.rerun()

    if len(appliances) > 0:
        # Calculate costs
        curr_rate, best_rate, _ = calculate_savings(datetime.datetime.now().hour)

        total_kwh = 0
        total_cost_peak = 0
        total_cost_offpeak = 0

        for _, app in appliances.iterrows():
            kwh = (app['wattage'] / 1000) * app['daily_hours']
            total_kwh += kwh
            total_cost_peak += kwh * 7.20  # Peak rate
            total_cost_offpeak += kwh * 5.40  # Off-peak rate

        # Summary
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Appliances", len(appliances))
        with col2:
            st.metric("Daily Usage", f"{total_kwh:.1f} kWh")
        with col3:
            st.metric("Monthly Cost (Peak)", f"₹{total_cost_peak * 30:.0f}")
        with col4:
            savings_monthly = (total_cost_peak - total_cost_offpeak) * 30
            st.metric("Potential Monthly Savings", f"₹{savings_monthly:.0f}", "by shifting to off-peak")

        # Display appliances
        st.markdown("#### Your Appliance List")
        for _, app in appliances.iterrows():
            kwh = (app['wattage'] / 1000) * app['daily_hours']
            daily_cost = kwh * curr_rate
            col_d1, col_d2, col_d3, col_d4 = st.columns([3, 1, 1, 1])
            with col_d1:
                st.markdown(f"**{app['name']}**")
            with col_d2:
                st.caption(f"{app['wattage']}W")
            with col_d3:
                st.caption(f"₹{daily_cost:.1f}/day")
            with col_d4:
                if st.button("🗑️", key=f"del_{app['id']}"):
                    delete_appliance(app['id'])
                    st.rerun()
    else:
        st.info("No appliances added yet. Add your home appliances above to start tracking energy usage!")

    st.markdown("---")

    # ── Savings Logger ──
    st.subheader("💰 Log Energy Savings")
    st.markdown("Record when you follow a tip (like shifting usage to off-peak hours).")

    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        save_amount = st.number_input("Amount Saved (₹)", min_value=0.0, max_value=1000.0, value=5.0, step=0.5)
    with col_s2:
        save_kwh = st.number_input("kWh Saved", min_value=0.0, max_value=100.0, value=1.0, step=0.5)
    with col_s3:
        save_tip = st.text_input("Tip Followed", value="Shifted washing to off-peak")
    if st.button("📝 Log Savings"):
        log_savings(district, save_amount, save_kwh, save_tip)
        st.success("Savings logged!")
        st.rerun()

    # ── Savings History ──
    history = get_savings_history()
    if len(history) > 0:
        st.markdown("#### Savings History (Last 30 entries)")
        total_saved = history['amount_saved'].sum()
        total_kwh_saved = history['kwh_saved'].sum()

        col1, col2 = st.columns(2)
        with col1:
            st.metric("💰 Total Money Saved", f"₹{total_saved:.0f}")
        with col2:
            st.metric("⚡ Total Energy Saved", f"{total_kwh_saved:.1f} kWh")

        st.dataframe(
            history[['date', 'amount_saved', 'kwh_saved', 'tip_followed']].rename(columns={
                'date': 'Date', 'amount_saved': 'Saved (₹)', 'kwh_saved': 'kWh Saved', 'tip_followed': 'Action Taken'
            }),
            use_container_width=True, height=300
        )
