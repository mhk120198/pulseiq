import streamlit as st
import duckdb
import plotly.express as px
import pandas as pd

# Page Configuration
st.set_page_config(
    page_title="PulseIQ · Workforce & Headcount Dashboard",
    page_icon="📊",
    layout="wide"
)

# Color Palette (Max 3 meaningful colors: Slate Navy, Teal Accent, Soft Gray)
PRIMARY_COLOR = "#1e293b"
ACCENT_COLOR = "#0ea5e9"
MUTED_COLOR = "#94a3b8"

# Connect to DuckDB database in read-only mode
@st.cache_resource
def get_db_connection():
    return duckdb.connect("pulseiq.duckdb", read_only=True)

con = get_db_connection()

# App Header
st.title("📊 PulseIQ Workforce & Headcount Dashboard")
st.markdown("Executive workforce analytics powered by governed semantic metric views.")
st.markdown("---")

# --- SIDEBAR FILTERS ---
st.sidebar.header("Global Filters")

# Fetch available departments from metric views
departments_df = con.execute("SELECT DISTINCT department_id FROM m01_headcount ORDER BY department_id").fetchdf()
all_depts = departments_df['department_id'].tolist()
selected_depts = st.sidebar.multiselect("Select Departments", options=all_depts, default=all_depts)

# Fetch date range bounds
date_bounds = con.execute("SELECT MIN(month_start_date), MAX(month_start_date) FROM m01_headcount").fetchone()
start_date, end_date = st.sidebar.date_input("Date Range Filter", [pd.to_datetime(date_bounds[0]), pd.to_datetime(date_bounds[1])])

# --- DATA QUERYING FROM GOVERNED VIEWS & DIMENSIONS ---
dept_filter_sql = f"WHERE department_id IN ({', '.join([repr(d) for d in selected_depts])})" if selected_depts else ""

# 1. KPI Metrics
latest_headcount = con.execute(f"SELECT SUM(headcount) FROM m01_headcount {dept_filter_sql} AND month_start_date = (SELECT MAX(month_start_date) FROM m01_headcount)").fetchone()[0] or 0
avg_attrition = con.execute(f"SELECT ROUND(AVG(attrition_rate_monthly), 2) FROM m04_attrition_rate_monthly {dept_filter_sql}").fetchone()[0] or 0
total_hires = con.execute(f"SELECT SUM(hires) FROM m02_hires {dept_filter_sql}").fetchone()[0] or 0

# --- KPI CARDS SECTION ---
st.subheader("Key Performance Indicators")
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(label="Total Active Headcount", value=f"{int(latest_headcount):,}")
with col2:
    st.metric(label="Average Monthly Attrition", value=f"{avg_attrition}%")
with col3:
    st.metric(label="Total Recorded Hires", value=f"{int(total_hires):,}")

st.markdown("---")

# --- CHART 1: HEADCOUNT TREND OVER TIME ---
st.subheader("1. Headcount Growth Trend")
trend_df = con.execute(f"""
    SELECT month_start_date, SUM(headcount) as total_headcount 
    FROM m01_headcount 
    {dept_filter_sql} 
    GROUP BY month_start_date 
    ORDER BY month_start_date
""").fetchdf()

fig_trend = px.line(
    trend_df, x='month_start_date', y='total_headcount',
    markers=True,
    labels={'month_start_date': 'Month', 'total_headcount': 'Active Headcount'}
)
fig_trend.update_traces(line_color=ACCENT_COLOR, marker_color=PRIMARY_COLOR)
fig_trend.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
st.plotly_chart(fig_trend, width="stretch")

peak_hc = int(trend_df['total_headcount'].max()) if not trend_df.empty else 0
st.markdown(f"> **Finding:** Active headcount reached a peak of **{peak_hc:,}** employees during the selected reporting timeline.")

st.markdown("---")

# --- CHART 2: DEPARTMENT BREAKDOWN MIX ---
st.subheader("2. Department Headcount Distribution")
dept_mix_df = con.execute(f"""
    SELECT department_id, SUM(headcount) as headcount 
    FROM m01_headcount 
    {dept_filter_sql} 
    AND month_start_date = (SELECT MAX(month_start_date) FROM m01_headcount)
    GROUP BY department_id 
    ORDER BY headcount DESC
""").fetchdf()

fig_dept = px.bar(
    dept_mix_df, x='department_id', y='headcount',
    labels={'department_id': 'Department', 'headcount': 'Headcount'},
    color_discrete_sequence=[PRIMARY_COLOR]
)
fig_dept.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
st.plotly_chart(fig_dept, width="stretch")

top_dept = dept_mix_df.iloc[0]['department_id'] if not dept_mix_df.empty else 'N/A'
top_dept_count = int(dept_mix_df.iloc[0]['headcount']) if not dept_mix_df.empty else 0
st.markdown(f"> **Finding:** **{top_dept}** remains the largest department with **{top_dept_count}** active employees.")

st.markdown("---")

# --- CHART 3: LOCATION TIER CHART ---
st.subheader("3. Workforce Distribution by City Tier")
tier_df = con.execute("""
    SELECT l.city_tier, COUNT(e.employee_id) as employee_count
    FROM dim_employee e
    JOIN dim_location l ON e.work_location = l.work_location
    WHERE e.is_current = 'Y'
    GROUP BY l.city_tier
    ORDER BY employee_count DESC
""").fetchdf()

fig_tier = px.pie(
    tier_df, names='city_tier', values='employee_count',
    hole=0.4,
    color_discrete_sequence=[PRIMARY_COLOR, ACCENT_COLOR, MUTED_COLOR]
)
fig_tier.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
st.plotly_chart(fig_tier, width="stretch")

top_tier = tier_df.iloc[0]['city_tier'] if not tier_df.empty else 'N/A'
top_tier_count = int(tier_df.iloc[0]['employee_count']) if not tier_df.empty else 0
st.markdown(f"> **Finding:** **{top_tier}** locations host the majority of the workforce, accounting for **{top_tier_count}** active employees.")

st.markdown("---")

# --- CHART 4: WORK MODE CHART ---
st.subheader("4. Workforce Breakdown by Work Mode")
mode_df = con.execute("""
    SELECT work_mode, COUNT(employee_id) as employee_count
    FROM dim_employee
    WHERE is_current = 'Y'
    GROUP BY work_mode
    ORDER BY employee_count DESC
""").fetchdf()

fig_mode = px.bar(
    mode_df, x='work_mode', y='employee_count',
    labels={'work_mode': 'Work Mode', 'employee_count': 'Active Employees'},
    color_discrete_sequence=[ACCENT_COLOR]
)
fig_mode.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=320)
st.plotly_chart(fig_mode, width="stretch")

top_mode = mode_df.iloc[0]['work_mode'] if not mode_df.empty else 'N/A'
top_mode_count = int(mode_df.iloc[0]['employee_count']) if not mode_df.empty else 0
st.markdown(f"> **Finding:** The **{top_mode}** working arrangement is the most prevalent model, supporting **{top_mode_count}** employees.")

con.close()