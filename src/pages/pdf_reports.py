"""
Page 7: PDF Dispatch Reports — Generate downloadable daily grid reports.
Uses fpdf2 for PDF generation.
"""
import streamlit as st
import pandas as pd
import numpy as np
import datetime
import io
import os, sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.shared_ui import DISTRICT_CAPACITIES, get_live_weather
from src.prediction import predict_next_24h
from src.scoring_engine import calculate_grid_health_score, get_risk_status
from src.recommendations import generate_recommendations, calculate_savings

try:
    from fpdf import FPDF
except ImportError:
    FPDF = None


class GridReportPDF(FPDF):
    """Custom PDF report generator."""

    def header(self):
        self.set_font('Helvetica', 'B', 18)
        self.set_text_color(16, 185, 129)  # Green
        self.cell(0, 12, 'MinnalFlow Grid Dispatch Report', new_x="LMARGIN", new_y="NEXT", align='C')
        self.set_font('Helvetica', '', 10)
        self.set_text_color(150, 150, 150)
        self.cell(0, 6, f'Generated: {datetime.datetime.now().strftime("%B %d, %Y at %I:%M %p")}', new_x="LMARGIN", new_y="NEXT", align='C')
        self.ln(5)
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}} | MinnalFlow AI Grid Management', align='C')

    def add_section(self, title):
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(60, 100, 200)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def add_kv(self, key, value, color=(50, 50, 50)):
        self.set_font('Helvetica', '', 10)
        self.set_text_color(100, 100, 100)
        self.cell(60, 7, key + ":")
        self.set_text_color(*color)
        self.set_font('Helvetica', 'B', 10)
        self.cell(0, 7, str(value), new_x="LMARGIN", new_y="NEXT")

    def add_table(self, headers, rows):
        self.set_font('Helvetica', 'B', 9)
        self.set_fill_color(240, 240, 240)
        col_width = (self.w - 20) / len(headers)
        for h in headers:
            self.cell(col_width, 7, h, border=1, fill=True, align='C')
        self.ln()
        self.set_font('Helvetica', '', 8)
        self.set_text_color(50, 50, 50)
        for row in rows:
            for val in row:
                self.cell(col_width, 6, str(val), border=1, align='C')
            self.ln()


def render(lang, t, district, df):
    st.title("📄 PDF Dispatch Reports")
    st.markdown(f"**Generate a professional grid dispatch report for {district}.**")

    if FPDF is None:
        st.error("PDF generation requires the `fpdf2` library. Install it with `pip install fpdf2`.")
        return

    df_dist = df[df['district'] == district].sort_values('timestamp').reset_index(drop=True)
    base_cap = DISTRICT_CAPACITIES[district]
    now = datetime.datetime.now()
    today = datetime.date.today()

    # ── Report Configuration ──
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        report_date = st.date_input("Report Date", value=today)
    with col2:
        report_type = st.selectbox("Report Type", ["Daily Summary", "24-Hour Forecast", "Full Comprehensive"])

    # Get data for the date
    df_day = df_dist[df_dist['timestamp'].dt.date == report_date].copy()

    if len(df_day) < 24:
        st.warning("Not enough data for this date. Using most recent available data.")
        df_day = df_dist.tail(24).copy()

    # Get current weather
    live = get_live_weather(district)
    if live:
        curr_rain, curr_wind, curr_temp = live['rainfall'], live['wind_speed'], live['temperature']
    else:
        last = df_day.iloc[-1]
        curr_rain, curr_wind, curr_temp = last['rainfall'], last['wind_speed'], last['temperature']

    curr_load = df_day.iloc[-1]['load_mw']
    score = calculate_grid_health_score(curr_load, curr_rain, curr_wind, curr_temp, base_cap)
    status = get_risk_status(score)

    # Preview
    st.markdown("---")
    st.subheader("📋 Report Preview")

    col_p1, col_p2, col_p3, col_p4 = st.columns(4)
    with col_p1:
        st.metric("District", district)
    with col_p2:
        st.metric("Grid Status", status)
    with col_p3:
        st.metric("Grid Score", f"{score}/100")
    with col_p4:
        st.metric("Load", f"{int((curr_load / base_cap) * 100)}%")

    # ── Generate PDF ──
    if st.button("📥 Generate & Download Report", type="primary", use_container_width=True):
        with st.spinner("Generating PDF report..."):
            pdf = GridReportPDF()
            pdf.alias_nb_pages()
            pdf.add_page()

            # Section 1: District Overview
            pdf.add_section("1. District Overview")
            pdf.add_kv("District", district)
            pdf.add_kv("Report Date", report_date.strftime("%B %d, %Y"))
            pdf.add_kv("Grid Capacity", f"{base_cap} MW")
            pdf.add_kv("Current Load", f"{curr_load:.0f} MW ({int((curr_load / base_cap) * 100)}%)")

            status_colors = {"Stable": (16, 185, 129), "Moderate": (245, 158, 11), "Risky": (239, 68, 68), "Critical": (153, 27, 27)}
            pdf.add_kv("Grid Health Score", f"{score}/100", status_colors.get(status, (50, 50, 50)))
            pdf.add_kv("Risk Status", status, status_colors.get(status, (50, 50, 50)))
            pdf.ln(5)

            # Section 2: Weather
            pdf.add_section("2. Weather Conditions")
            pdf.add_kv("Temperature", f"{curr_temp:.1f}°C")
            pdf.add_kv("Rainfall", f"{curr_rain:.1f} mm/hr")
            pdf.add_kv("Wind Speed", f"{curr_wind:.1f} km/h")
            weather_status = "Heavy Rain Alert" if curr_rain > 15 else "Moderate Rain" if curr_rain > 5 else "Clear"
            pdf.add_kv("Weather Alert", weather_status)
            pdf.ln(5)

            # Section 3: Recommendations
            pdf.add_section("3. Recommendations")
            recs = generate_recommendations(score, curr_load / base_cap, curr_rain, curr_wind, now.hour)
            for alert in recs["alerts"]:
                pdf.set_font('Helvetica', '', 10)
                pdf.set_text_color(80, 80, 80)
                pdf.multi_cell(0, 6, f"[{alert['type'].upper()}] {alert['title']}: {alert['msg']}")
                pdf.ln(2)

            if recs["appliances_to_avoid"]:
                pdf.add_kv("Appliances to Avoid", ", ".join(recs["appliances_to_avoid"]), (200, 50, 50))
            if recs["appliances_safe"]:
                pdf.add_kv("Safe to Use", ", ".join(recs["appliances_safe"]), (16, 185, 129))
            pdf.ln(5)

            # Section 4: Hourly Data (if comprehensive)
            if report_type in ["24-Hour Forecast", "Full Comprehensive"]:
                pdf.add_section("4. Hourly Load Data")
                headers = ["Time", "Load (MW)", "Temp (°C)", "Rain (mm)", "Wind (km/h)"]
                rows = []
                for _, row in df_day.iterrows():
                    rows.append([
                        row['timestamp'].strftime('%I:%M %p'),
                        f"{row['load_mw']:.0f}",
                        f"{row['temperature']:.1f}",
                        f"{row['rainfall']:.1f}",
                        f"{row['wind_speed']:.1f}"
                    ])
                pdf.add_table(headers, rows[:24])

            # Section 5: Tariff Info
            if report_type == "Full Comprehensive":
                pdf.add_page()
                pdf.add_section("5. KSEB Tariff Information")
                pdf.add_kv("Peak Hours (6-10 PM)", "₹7.20/unit")
                pdf.add_kv("Normal Hours (6 AM-6 PM)", "₹6.00/unit")
                pdf.add_kv("Off-Peak Hours (10 PM-6 AM)", "₹5.40/unit")
                curr_rate, best_rate, shift_time = calculate_savings(now.hour)
                pdf.ln(3)
                pdf.add_kv("Current Rate", f"₹{curr_rate}/unit")
                pdf.add_kv("Best Available Rate", f"₹{best_rate}/unit")
                pdf.add_kv("Recommended Shift", shift_time)

            # Output
            pdf_bytes = pdf.output()
            filename = f"MinnalFlow_Report_{district}_{report_date.strftime('%Y%m%d')}.pdf"

            st.download_button(
                label="📥 Download PDF Report",
                data=bytes(pdf_bytes),
                file_name=filename,
                mime="application/pdf",
                use_container_width=True
            )
            st.success(f"Report generated: {filename}")
