"""
dashboard/app.py
----------------
Streamlit UI for the College Event Registration & Attendance Analytics Platform.

Features:
  - File uploaders for registration and attendance datasets
  - One-click ETL pipeline trigger
  - Metric cards: total registrations, attendance, events
  - 4 interactive Plotly charts: Bar, Histogram, Pie, Line
  - Tabbed data views: Cleaned, Rejected, Anomalies, Event Summary
"""

import sys
import os

# Ensure project root is on the path so etl imports work
_DASHBOARD_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_DASHBOARD_DIR)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from etl.config_loader import (
    get_all_departments,
    get_all_events,
    get_all_years,
    get_allowed_domains,
)
from etl.extract import read_file, save_raw
from etl.validate import run_registration_validation, run_attendance_validation
from etl.transform import (
    remove_duplicates,
    standardize_event_names,
    flag_unregistered_attendance,
    calculate_event_summary,
    save_cleaned,
    save_rejected,
)
from etl.load import init_db, load_registrations, load_attendance, load_event_summary, load_anomalies

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="College Event Analytics",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS – modern dark glassmorphism theme
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Dark gradient background */
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #1a1a2e 40%, #16213e 100%);
    color: #e2e8f0;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: rgba(255,255,255,0.05);
    border-right: 1px solid rgba(255,255,255,0.08);
    backdrop-filter: blur(12px);
}

/* Hero header – compact */
.hero-header {
    background: linear-gradient(135deg, rgba(99,102,241,0.25) 0%, rgba(168,85,247,0.15) 100%);
    border: 1px solid rgba(99,102,241,0.35);
    border-radius: 12px;
    padding: 0.9rem 1.8rem;
    margin-bottom: 1rem;
    backdrop-filter: blur(10px);
    display: flex;
    align-items: center;
    gap: 1rem;
}

.hero-header h1 {
    font-size: 1.3rem;
    font-weight: 700;
    background: linear-gradient(90deg, #818cf8, #c084fc, #38bdf8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}

.hero-header p {
    color: #94a3b8;
    font-size: 0.8rem;
    margin: 0;
}

/* Chart card wrapper */
.chart-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 0.5rem 0.8rem 0.8rem 0.8rem;
    margin-bottom: 0.8rem;
}

.chart-title {
    font-size: 0.78rem;
    font-weight: 600;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-bottom: 0.3rem;
    padding: 0.25rem 0.4rem;
    background: rgba(99,102,241,0.12);
    border-left: 3px solid #6366f1;
    border-radius: 0 4px 4px 0;
    display: inline-block;
}

/* Metric cards – compact */
.metric-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 10px;
    padding: 0.75rem 1rem;
    text-align: center;
    backdrop-filter: blur(8px);
    transition: transform 0.2s ease, border-color 0.2s ease;
    height: 100%;
}

.metric-card:hover {
    transform: translateY(-2px);
    border-color: rgba(99,102,241,0.5);
}

.metric-card .icon {
    font-size: 1.3rem;
    margin-bottom: 0.2rem;
}

.metric-card .value {
    font-size: 1.7rem;
    font-weight: 700;
    color: #818cf8;
    line-height: 1;
    margin-bottom: 0.15rem;
}

.metric-card .label {
    font-size: 0.72rem;
    color: #94a3b8;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Section headings – compact */
.section-title {
    font-size: 0.95rem;
    font-weight: 600;
    color: #c084fc;
    margin: 0.8rem 0 0.5rem 0;
    padding-bottom: 0.3rem;
    border-bottom: 1px solid rgba(192,132,252,0.2);
}

/* Status pill badges */
.badge-success {
    background: rgba(34,197,94,0.15);
    color: #4ade80;
    border: 1px solid rgba(34,197,94,0.3);
    border-radius: 20px;
    padding: 0.2rem 0.8rem;
    font-size: 0.8rem;
    font-weight: 600;
}

.badge-error {
    background: rgba(239,68,68,0.15);
    color: #f87171;
    border: 1px solid rgba(239,68,68,0.3);
    border-radius: 20px;
    padding: 0.2rem 0.8rem;
    font-size: 0.8rem;
    font-weight: 600;
}

/* Run button */
div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    font-size: 1rem;
    padding: 0.7rem 2rem;
    width: 100%;
    transition: opacity 0.2s ease, transform 0.2s ease;
    box-shadow: 0 4px 15px rgba(99,102,241,0.35);
}

div[data-testid="stButton"] > button:hover {
    opacity: 0.9;
    transform: translateY(-1px);
}

/* Dataframes */
[data-testid="stDataFrame"] {
    border-radius: 10px;
    overflow: hidden;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: rgba(255,255,255,0.04);
    border: 1px dashed rgba(99,102,241,0.4);
    border-radius: 12px;
    padding: 0.5rem;
}

/* Tab styling */
button[data-baseweb="tab"] {
    font-weight: 500;
}

/* Divider */
hr {
    border-color: rgba(255,255,255,0.06);
    margin: 1.5rem 0;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Hero header
# ---------------------------------------------------------------------------
st.markdown("""
<div class="hero-header">
    <div>
        <h1>🎓 College Event Analytics</h1>
        <p>ETL-driven Registration &amp; Attendance Intelligence Platform</p>
    </div>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar – file uploaders & controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📁 Upload Datasets")
    st.markdown("---")

    reg_file = st.file_uploader(
        "Registration Dataset",
        type=["csv", "xls", "xlsx"],
        key="reg_uploader",
        help="Expected columns: registration_id, email_id, department, year, event_name, registration_date",
    )

    st.markdown("")

    att_file = st.file_uploader(
        "Attendance Dataset",
        type=["csv", "xls", "xlsx"],
        key="att_uploader",
        help="Expected columns: email_id, event_name, checkin_time, attendance_status",
    )

    st.markdown("---")
    run_btn = st.button("🚀 Run ETL Pipeline", use_container_width=True)

    st.markdown("")
    sample_btn = st.button("🧪 Load Sample Data & Run", use_container_width=True, help="Loads the built-in sample CSVs from data/raw/ for quick testing")

    st.markdown("---")
    st.markdown("#### ⚙️ Config Preview")
    with st.expander("Departments"):
        try:
            st.write(get_all_departments())
        except Exception:
            st.warning("departments.json not found")

    with st.expander("Events"):
        try:
            st.write(get_all_events())
        except Exception:
            st.warning("events.json not found")

    with st.expander("Allowed Domains"):
        try:
            st.write(get_allowed_domains())
        except Exception:
            st.warning("email_domains.json not found")


# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
for key in [
    "reg_cleaned", "reg_rejected",
    "att_cleaned", "att_rejected",
    "anomalies", "event_summary",
    "pipeline_ran", "pipeline_error",
]:
    if key not in st.session_state:
        st.session_state[key] = None

st.session_state.setdefault("pipeline_ran", False)
st.session_state.setdefault("pipeline_error", "")


# ---------------------------------------------------------------------------
# ETL pipeline execution
# ---------------------------------------------------------------------------
def run_pipeline(reg_file, att_file):
    """Executes the full ETL pipeline and stores results in session state."""
    progress = st.progress(0, text="Initialising database…")

    # Step 1 – Init DB
    init_db()
    progress.progress(10, text="Loading validation config…")

    # Step 2 – Load prerequisite data
    departments = get_all_departments()
    events = get_all_events()
    years = get_all_years()

    # -----------------------------------------------------------------------
    # REGISTRATION PIPELINE
    # -----------------------------------------------------------------------
    progress.progress(20, text="Extracting registration data…")
    reg_raw = read_file(reg_file)
    save_raw(reg_raw, "registrations")

    progress.progress(35, text="Validating registration records…")
    reg_cleaned, reg_rejected = run_registration_validation(reg_raw, departments, events, years)

    progress.progress(50, text="Deduplicating & transforming registrations…")
    if not reg_cleaned.empty:
        reg_cleaned = remove_duplicates(reg_cleaned, subset=["registration_id"])
        reg_cleaned = standardize_event_names(reg_cleaned, events)
        save_cleaned(reg_cleaned, "registrations")

    if not reg_rejected.empty:
        save_rejected(reg_rejected, "registrations")

    # -----------------------------------------------------------------------
    # ATTENDANCE PIPELINE
    # -----------------------------------------------------------------------
    progress.progress(60, text="Extracting attendance data…")
    att_raw = read_file(att_file)
    save_raw(att_raw, "attendance")

    progress.progress(70, text="Validating attendance records…")
    att_cleaned, att_rejected = run_attendance_validation(att_raw, events)

    progress.progress(80, text="Deduplicating & transforming attendance…")
    if not att_cleaned.empty:
        att_cleaned = remove_duplicates(att_cleaned, subset=["email_id", "event_name"])
        att_cleaned = standardize_event_names(att_cleaned, events)
        save_cleaned(att_cleaned, "attendance")

    if not att_rejected.empty:
        save_rejected(att_rejected, "attendance")

    # -----------------------------------------------------------------------
    # BUSINESS VALIDATION
    # -----------------------------------------------------------------------
    progress.progress(87, text="Running business validation…")
    anomalies = flag_unregistered_attendance(reg_cleaned, att_cleaned)
    event_summary = calculate_event_summary(reg_cleaned, att_cleaned)

    # -----------------------------------------------------------------------
    # LOAD TO SQLITE
    # -----------------------------------------------------------------------
    progress.progress(93, text="Loading data into SQLite…")
    load_registrations(reg_cleaned)
    load_attendance(att_cleaned)
    load_event_summary(event_summary)
    load_anomalies(anomalies)

    progress.progress(100, text="✅ Pipeline complete!")

    # Store in session state
    st.session_state.reg_cleaned = reg_cleaned
    st.session_state.reg_rejected = reg_rejected
    st.session_state.att_cleaned = att_cleaned
    st.session_state.att_rejected = att_rejected
    st.session_state.anomalies = anomalies
    st.session_state.event_summary = event_summary
    st.session_state.pipeline_ran = True
    st.session_state.pipeline_error = ""


# Trigger pipeline via upload
if run_btn:
    if reg_file is None or att_file is None:
        st.warning("⚠️ Please upload **both** the Registration and Attendance datasets before running.")
    else:
        try:
            run_pipeline(reg_file, att_file)
            st.success("✅ ETL pipeline completed successfully!")
        except Exception as e:
            st.session_state.pipeline_error = str(e)
            st.session_state.pipeline_ran = False
            st.error(f"❌ Pipeline failed: {e}")

# Trigger pipeline via sample data
if sample_btn:
    import io
    _raw_dir = os.path.join(_PROJECT_ROOT, "data", "raw")
    _sample_reg = os.path.join(_raw_dir, "sample_registrations.csv")
    _sample_att = os.path.join(_raw_dir, "sample_attendance.csv")
    if not os.path.exists(_sample_reg) or not os.path.exists(_sample_att):
        st.error("❌ Sample files not found in data/raw/. Please ensure sample_registrations.csv and sample_attendance.csv exist.")
    else:
        try:
            with open(_sample_reg, "rb") as f:
                reg_buf = io.BytesIO(f.read())
                reg_buf.name = "sample_registrations.csv"
            with open(_sample_att, "rb") as f:
                att_buf = io.BytesIO(f.read())
                att_buf.name = "sample_attendance.csv"
            run_pipeline(reg_buf, att_buf)
            st.success("✅ Sample data loaded and pipeline completed successfully!")
        except Exception as e:
            st.session_state.pipeline_error = str(e)
            st.session_state.pipeline_ran = False
            st.error(f"❌ Pipeline failed: {e}")


# ---------------------------------------------------------------------------
# Dashboard – only rendered after a successful pipeline run
# ---------------------------------------------------------------------------
if st.session_state.pipeline_ran:
    reg_cleaned: pd.DataFrame = st.session_state.reg_cleaned
    reg_rejected: pd.DataFrame = st.session_state.reg_rejected
    att_cleaned: pd.DataFrame = st.session_state.att_cleaned
    att_rejected: pd.DataFrame = st.session_state.att_rejected
    anomalies: pd.DataFrame = st.session_state.anomalies
    event_summary: pd.DataFrame = st.session_state.event_summary

    # -------------------------------------------------------------------------
    # Metric cards – compact row
    # -------------------------------------------------------------------------
    st.markdown('<p class="section-title">📊 Overview</p>', unsafe_allow_html=True)

    total_reg = len(reg_cleaned) if reg_cleaned is not None else 0
    total_att = len(att_cleaned[att_cleaned["attendance_status"] == "Present"]) if (att_cleaned is not None and not att_cleaned.empty) else 0
    total_events = reg_cleaned["event_name"].nunique() if (reg_cleaned is not None and not reg_cleaned.empty) else 0
    total_anomalies = len(anomalies) if (anomalies is not None and not anomalies.empty) else 0
    total_rejected = (len(reg_rejected) if (reg_rejected is not None and not reg_rejected.empty) else 0) + \
                     (len(att_rejected) if (att_rejected is not None and not att_rejected.empty) else 0)

    mc1, mc2, mc3, mc4, mc5 = st.columns(5)
    for col, icon, val, label in [
        (mc1, "📋", total_reg,       "Registrations"),
        (mc2, "✅", total_att,       "Present"),
        (mc3, "🎯", total_events,    "Events"),
        (mc4, "⚠️", total_anomalies, "Anomalies"),
        (mc5, "🚫", total_rejected,  "Rejected"),
    ]:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="icon">{icon}</div>
                <div class="value">{val}</div>
                <div class="label">{label}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # =========================================================================
    # CHARTS SECTION – 2×2 grid with named titles
    # =========================================================================
    st.markdown('<p class="section-title">📈 Analytics Charts</p>', unsafe_allow_html=True)

    # Shared Plotly layout defaults (transparent, compact, dark)
    _CHART_LAYOUT = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#cbd5e1", size=11),
        margin=dict(l=30, r=20, t=10, b=40),
        height=240,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    font=dict(size=10)),
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)", linecolor="rgba(255,255,255,0.1)",
                   tickfont=dict(size=10)),
        yaxis=dict(gridcolor="rgba(255,255,255,0.06)", linecolor="rgba(255,255,255,0.1)",
                   tickfont=dict(size=10)),
    )
    _COLORS = ["#6366f1", "#22d3ee", "#f472b6", "#34d399", "#fb923c"]

    if event_summary is not None and not event_summary.empty:
        row1_left, row1_right = st.columns(2, gap="small")
        row2_left, row2_right = st.columns(2, gap="small")

        # ------------------------------------------------------------------
        # Chart 1 – BAR CHART: Registrations vs Present per Event
        # ------------------------------------------------------------------
        with row1_left:
            st.markdown('<span class="chart-title">📊 Bar Chart — Registrations vs Present per Event</span>',
                        unsafe_allow_html=True)
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(
                name="Registered",
                x=event_summary["event_name"],
                y=event_summary["total_registered"],
                marker_color="#6366f1",
                marker_line_width=0,
            ))
            fig_bar.add_trace(go.Bar(
                name="Present",
                x=event_summary["event_name"],
                y=event_summary["total_present"],
                marker_color="#22d3ee",
                marker_line_width=0,
            ))
            fig_bar.update_layout(**_CHART_LAYOUT, barmode="group")
            st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

        # ------------------------------------------------------------------
        # Chart 2 – HISTOGRAM: Distribution of Registrations by Department
        # ------------------------------------------------------------------
        with row1_right:
            st.markdown('<span class="chart-title">📉 Histogram — Student Registrations by Department</span>',
                        unsafe_allow_html=True)
            if reg_cleaned is not None and not reg_cleaned.empty and "department" in reg_cleaned.columns:
                dept_counts = reg_cleaned["department"].value_counts().reset_index()
                dept_counts.columns = ["department", "count"]
                fig_hist = go.Figure(go.Bar(
                    x=dept_counts["department"],
                    y=dept_counts["count"],
                    marker_color=_COLORS[:len(dept_counts)],
                    marker_line_width=0,
                    name="Students",
                    showlegend=False,
                ))
                fig_hist.update_layout(**_CHART_LAYOUT)
                st.plotly_chart(fig_hist, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("No department data available.")

        # ------------------------------------------------------------------
        # Chart 3 – PIE CHART: Attendance Status Breakdown
        # ------------------------------------------------------------------
        with row2_left:
            st.markdown('<span class="chart-title">🥧 Pie Chart — Attendance Status Breakdown</span>',
                        unsafe_allow_html=True)
            if att_cleaned is not None and not att_cleaned.empty and "attendance_status" in att_cleaned.columns:
                status_counts = att_cleaned["attendance_status"].value_counts().reset_index()
                status_counts.columns = ["status", "count"]
                fig_pie = go.Figure(go.Pie(
                    labels=status_counts["status"],
                    values=status_counts["count"],
                    hole=0.45,
                    marker=dict(colors=["#22d3ee", "#f472b6"], line=dict(color="rgba(0,0,0,0)", width=0)),
                    textfont=dict(size=11),
                    showlegend=True,
                ))
                pie_layout = {k: v for k, v in _CHART_LAYOUT.items()
                              if k not in ("xaxis", "yaxis")}
                pie_layout["margin"] = dict(l=10, r=10, t=10, b=10)
                fig_pie.update_layout(**pie_layout)
                st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("No attendance data available.")

        # ------------------------------------------------------------------
        # Chart 4 – LINE CHART: Attendance % Trend across Events
        # ------------------------------------------------------------------
        with row2_right:
            st.markdown('<span class="chart-title">📈 Line Chart — Attendance % Trend per Event</span>',
                        unsafe_allow_html=True)
            fig_line = go.Figure()
            fig_line.add_trace(go.Scatter(
                x=event_summary["event_name"],
                y=event_summary["attendance_percentage"],
                mode="lines+markers",
                name="Attendance %",
                line=dict(color="#34d399", width=2.5),
                marker=dict(size=7, color="#34d399",
                            line=dict(color="#0f0c29", width=1.5)),
                fill="tozeroy",
                fillcolor="rgba(52,211,153,0.08)",
            ))
            fig_line.add_trace(go.Scatter(
                x=event_summary["event_name"],
                y=[75] * len(event_summary),
                mode="lines",
                name="75% Target",
                line=dict(color="#fb923c", width=1.5, dash="dot"),
            ))
            fig_line.update_layout(**_CHART_LAYOUT)
            fig_line.update_yaxes(range=[0, 110])
            st.plotly_chart(fig_line, use_container_width=True, config={"displayModeBar": False})

        # Event summary table below charts
        st.markdown('<p class="section-title">📋 Event Summary Table</p>', unsafe_allow_html=True)
        display_summary = event_summary.copy()
        display_summary.columns = ["Event", "Registered", "Present", "Attendance %"]
        display_summary["Attendance %"] = display_summary["Attendance %"].apply(lambda x: f"{x:.1f}%")
        st.dataframe(display_summary, use_container_width=True, hide_index=True, height=180)

    else:
        st.info("Run the pipeline to see charts.")

    st.markdown("---")

    # -------------------------------------------------------------------------
    # Detailed data tabs
    # -------------------------------------------------------------------------
    st.markdown('<p class="section-title">🗂️ Detailed Records</p>', unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "✅ Cleaned Registrations",
        "🚫 Rejected Registrations",
        "📅 Cleaned Attendance",
        "⚠️ Anomalies",
        "📊 Event Summary",
    ])

    with tab1:
        if reg_cleaned is not None and not reg_cleaned.empty:
            st.caption(f"{len(reg_cleaned)} valid registration records")
            st.dataframe(reg_cleaned, use_container_width=True, hide_index=True)
        else:
            st.info("No cleaned registration records.")

    with tab2:
        cols2 = st.columns(2)
        with cols2[0]:
            st.markdown("**Registration Rejections**")
            if reg_rejected is not None and not reg_rejected.empty:
                st.caption(f"{len(reg_rejected)} rejected records")
                st.dataframe(reg_rejected, use_container_width=True, hide_index=True)
            else:
                st.success("No registration records were rejected.")

        with cols2[1]:
            st.markdown("**Attendance Rejections**")
            if att_rejected is not None and not att_rejected.empty:
                st.caption(f"{len(att_rejected)} rejected records")
                st.dataframe(att_rejected, use_container_width=True, hide_index=True)
            else:
                st.success("No attendance records were rejected.")

    with tab3:
        if att_cleaned is not None and not att_cleaned.empty:
            st.caption(f"{len(att_cleaned)} valid attendance records")
            st.dataframe(att_cleaned, use_container_width=True, hide_index=True)
        else:
            st.info("No cleaned attendance records.")

    with tab4:
        if anomalies is not None and not anomalies.empty:
            st.warning(f"⚠️ {len(anomalies)} anomalous attendance record(s) found.")
            st.dataframe(anomalies, use_container_width=True, hide_index=True)
        else:
            st.success("✅ No anomalies detected — all attendance records match registrations.")

    with tab5:
        if event_summary is not None and not event_summary.empty:
            st.dataframe(event_summary, use_container_width=True, hide_index=True)
        else:
            st.info("No event summary data.")

elif st.session_state.pipeline_error:
    st.error(f"Pipeline error: {st.session_state.pipeline_error}")
else:
    # Welcome state
    st.markdown("""
    <div style="
        background: rgba(255,255,255,0.04);
        border: 1px dashed rgba(99,102,241,0.3);
        border-radius: 16px;
        padding: 3rem;
        text-align: center;
        margin-top: 2rem;
    ">
        <div style="font-size: 3.5rem; margin-bottom: 1rem;">📂</div>
        <h3 style="color: #818cf8; margin-bottom: 0.5rem;">No Data Yet</h3>
        <p style="color: #94a3b8; max-width: 480px; margin: 0 auto;">
            Upload your <strong>Registration</strong> and <strong>Attendance</strong> datasets
            using the sidebar, then click <strong>Run ETL Pipeline</strong> to begin analysis.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Show expected column format
    st.markdown("<br>", unsafe_allow_html=True)
    exp1, exp2 = st.columns(2)
    with exp1:
        st.markdown('<p class="section-title">📋 Registration Dataset Format</p>', unsafe_allow_html=True)
        sample_reg = pd.DataFrame({
            "registration_id": ["R001", "R002"],
            "email_id": ["alice@gmail.com", "bob@college.edu"],
            "department": ["CSE", "IT"],
            "year": [2, 3],
            "event_name": ["Hackathon", "Workshop"],
            "registration_date": ["2024-03-01", "2024-03-02"],
        })
        st.dataframe(sample_reg, use_container_width=True, hide_index=True)

    with exp2:
        st.markdown('<p class="section-title">📅 Attendance Dataset Format</p>', unsafe_allow_html=True)
        sample_att = pd.DataFrame({
            "email_id": ["alice@gmail.com", "bob@college.edu"],
            "event_name": ["Hackathon", "Workshop"],
            "checkin_time": ["2024-03-01 09:00:00", "2024-03-02 10:30:00"],
            "attendance_status": ["Present", "Absent"],
        })
        st.dataframe(sample_att, use_container_width=True, hide_index=True)
