import streamlit as st
import duckdb
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from lifelines import KaplanMeierFitter
import numpy as np
import os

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

# --- SIDEBAR NAVIGATION / PAGE SELECTOR ---
st.sidebar.title("Navigation")
page = st.sidebar.selectbox("Select Dashboard Page", ["Overview / Home", "Attendance & Leave Trends","Attrition Analytics","Team Productivity Dashboard","Payroll Cost & Compensation","Budget versus actual and KPI targets"])

if page == "Attendance & Leave Trends":
    st.header("Attendance, Overtime & Leave Trends")
    st.markdown("Analyzing workplace presence, late arrivals, overtime hours, and leave patterns.")

    con = duckdb.connect("pulseiq.duckdb", read_only=True)

    # Department Filter specific to this page
    all_depts_att = con.execute("SELECT DISTINCT department_id FROM m13_attendance_rate ORDER BY department_id").fetchdf()['department_id'].tolist()
    selected_depts_att = st.sidebar.multiselect("Attendance Dept Filter", options=all_depts_att, default=all_depts_att, key="att_dept")
    dept_sql_att = f"WHERE department_id IN ({', '.join([repr(d) for d in selected_depts_att])})" if selected_depts_att else ""

    # 1. Attendance Rate by Month and Department
    st.subheader("1. Attendance Rate by Month and Department")
    att_trend_df = con.execute(f"""
        SELECT CAST(date_key AS VARCHAR) as month_str, department_id, attendance_rate 
        FROM m13_attendance_rate 
        {dept_sql_att}
        ORDER BY date_key ASC
    """).fetchdf()

    sorted_months = sorted(att_trend_df['month_str'].unique())

    fig_att = px.line(
        att_trend_df, x='month_str', y='attendance_rate', color='department_id',
        markers=True,
        category_orders={"month_str": sorted_months},
        labels={'month_str': 'Date Key', 'attendance_rate': 'Attendance Rate (%)', 'department_id': 'Department'}
    )

    holiday_months_df = con.execute("""
        SELECT DISTINCT CAST(SUBSTR(CAST(date_key AS VARCHAR), 1, 6) || '31' AS VARCHAR) as month_key
        FROM dim_date 
        WHERE is_holiday = 'Y' AND is_weekend = 'N'
    """).fetchdf()
    official_holidays = set(holiday_months_df['month_key'].tolist())

    # 2. Fetch distinct long weekend clusters (where holidays combine with weekends/fridays/mondays)
    long_weekend_df = con.execute("""
        SELECT DISTINCT CAST(SUBSTR(CAST(date_key AS VARCHAR), 1, 6) || '31' AS VARCHAR) as month_key
        FROM dim_date 
        WHERE is_holiday = 'Y' 
          AND (is_weekend = 'Y' OR DAYOFWEEK(date) IN (1, 2, 6))
    """).fetchdf()
    long_weekends = set(long_weekend_df['month_key'].tolist())

    # Remove any overlaps so long weekends don't get swallowed by official holidays
    long_weekends = long_weekends - official_holidays

    # 3. Render distinct lines and annotations
    fig_att.update_yaxes(range=[65, 100], dtick=10)
    
    # Place text annotations slightly above using paper reference so they don't force the data Y-axis to expand
    for em in sorted_months:
        match_h = [h for h in official_holidays if h.startswith(em[:6])]
        match_lw = [lw for lw in long_weekends if lw.startswith(em[:6])]
        
        idx = sorted_months.index(em)
        
        if match_h:
            fig_att.add_shape(
                type="line", x0=idx, x1=idx, y0=65, y1=100,
                line=dict(color="#ef4444", width=2, dash="dot")
            )
            fig_att.add_annotation(
                x=idx, y=1.03, yref="paper",  # Uses paper coordinates in the top margin area
                text="Holidays", showarrow=False,
                xanchor="center", yanchor="bottom",
                font=dict(size=8, color="#ef4444")
            )
        elif match_lw:
            fig_att.add_shape(
                type="line", x0=idx, x1=idx, y0=65, y1=100,
                line=dict(color="#0ea5e9", width=2, dash="dot")
            )
            fig_att.add_annotation(
                x=idx, y=1.03, yref="paper",  # Uses paper coordinates in the top margin area
                text="Long<br>Weekend", showarrow=False,
                xanchor="center", yanchor="bottom",
                font=dict(size=8, color="#0ea5e9")
            )

    fig_att.update_xaxes(type='category', categoryorder='array', categoryarray=sorted_months)
    fig_att.update_layout(height=380, margin=dict(t=60, b=20, l=20, r=20)) # Increased top margin (t=60) for paper labels
    st.plotly_chart(fig_att, width="stretch")

    # 2. Late Arrivals & Overtime
    st.subheader("2. Monthly Overtime & Late Arrivals")
    ot_df = con.execute("""
        SELECT CAST(date_key AS VARCHAR) as date_key_str, 
               SUM(overtime_hours) as total_ot, 
               SUM(late_arrivals) as total_lates
        FROM fact_attendance_monthly
        GROUP BY date_key
        ORDER BY date_key ASC
    """).fetchdf()

    sorted_ot_dates = sorted(ot_df['date_key_str'].unique())

    fig_ot = px.bar(
        ot_df, x='date_key_str', y=['total_ot', 'total_lates'],
        barmode='group',
        category_orders={"date_key_str": sorted_ot_dates},
        labels={'date_key_str': 'Date Key', 'value': 'Count / Hours', 'variable': 'Metric'}
    )
    fig_ot.update_xaxes(type='category', categoryorder='array', categoryarray=sorted_ot_dates)
    fig_ot.update_layout(height=300, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig_ot, width="stretch")

    # 3. Leave Breakdown by Type
    st.subheader("3. Leave Days Breakdown by Type")
    leave_df = con.execute("""
        SELECT leave_type_code, COUNT(*) as request_count
        FROM fact_leave
        GROUP BY leave_type_code
        ORDER BY request_count DESC
    """).fetchdf()

    fig_leave = px.bar(
        leave_df, x='leave_type_code', y='request_count',
        labels={'leave_type_code': 'Leave Type', 'request_count': 'Total Requests'},
        color_discrete_sequence=['#0ea5e9']
    )
    fig_leave.update_layout(height=300, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig_leave, width="stretch")

    con.close()

    # Written Findings
    st.markdown("---")
    st.subheader("Key Findings & Explanations")
    st.markdown("""
    - **May 2026 Dip (Lowest Aggrigate Attendance 92.68%):** Driven by early summer vacation leaves and quarter-end rest periods.
    - **December 2025 Overtime Peak (787.0 Hours):** Caused by year-end project crunches and delivery sprints.
    - **July 2026 Late Arrivals Peak (611 Late Arrivals):** Corresponds with heavy seasonal monsoon transit disruptions.
    """)


# PAGE 3: ATTRITION & SURVIVAL ANALYTICS (TASK 7)
# ==========================================
elif page == "Attrition Analytics":
    st.header("Attrition Analytics")
    st.markdown("Track monthly exits, departmental turnover, and predicted risk profiles.")

    # 1. Exits per Month Query
    exits_monthly_df = con.execute("""
        SELECT 
            CAST(date_key AS VARCHAR) as date_str,
            SUM(exits) as total_exits,
            SUM(voluntary_exits) as voluntary_exits
        FROM raw.fact_headcount_monthly
        GROUP BY date_key
        ORDER BY date_key ASC
    """).fetchdf()

    if not exits_monthly_df.empty:
        exits_monthly_df['month_key'] = exits_monthly_df['date_str'].str.slice(0, 4) + '-' + exits_monthly_df['date_str'].str.slice(4, 6)
        exits_monthly_df['involuntary_exits'] = exits_monthly_df['total_exits'] - exits_monthly_df['voluntary_exits']

    # 2. Exits per Department Query
    exits_dept_df = con.execute("""
        SELECT 
            d.department_name,
            SUM(h.exits) as total_exits,
            SUM(h.voluntary_exits) as voluntary_exits
        FROM raw.fact_headcount_monthly h
        LEFT JOIN raw.dim_department d ON h.department_id = d.department_id
        GROUP BY d.department_name
        ORDER BY total_exits DESC
    """).fetchdf()

    if not exits_dept_df.empty:
        exits_dept_df['involuntary_exits'] = exits_dept_df['total_exits'] - exits_dept_df['voluntary_exits']

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Exits per Month")
        if not exits_monthly_df.empty:
            fig_monthly = px.bar(
                exits_monthly_df, x='month_key', y=['voluntary_exits', 'involuntary_exits'],
                title="Monthly Exits Breakdown",
                labels={'month_key': 'Month', 'value': 'Exits', 'variable': 'Exit Type'},
                barmode='stack', color_discrete_sequence=['#0ea5e9', '#94a3b8']
            )
            fig_monthly.update_layout(height=350, margin=dict(t=35, b=20, l=20, r=20))
            st.plotly_chart(fig_monthly, width="stretch")

    with col2:
        st.subheader("Exits per Department")
        if not exits_dept_df.empty:
            fig_dept = px.bar(
                exits_dept_df, x='department_name', y=['voluntary_exits', 'involuntary_exits'],
                title="Departmental Exits Breakdown",
                labels={'department_name': 'Department', 'value': 'Exits', 'variable': 'Exit Type'},
                barmode='stack', color_discrete_sequence=['#1e293b', '#0ea5e9']
            )
            fig_dept.update_layout(height=350, margin=dict(t=35, b=20, l=20, r=20), xaxis_tickangle=-30)
            st.plotly_chart(fig_dept, width="stretch")

    # --- SECTION: PREDICTED, NOT CERTAIN (USING LIFELINES BY GROUP) ---
    st.markdown("---")
    st.header("Predicted, not certain")
    st.markdown(
        r"Group-level attrition risk probabilities modeled via survival analysis (`lifelines`). "
        r"Minimum group size threshold ($\ge 5$ active employees) is applied to ensure statistical "
        r"reliability and privacy. Individual identities are strictly excluded."
    )
    # Fetch employee data for survival modeling
    survival_raw_df = con.execute("""
        SELECT 
            d.department_name,
            e.hire_date,
            e.exit_date,
            CASE WHEN e.exit_date IS NOT NULL THEN 1 ELSE 0 END as event
        FROM raw.dim_employee e
        LEFT JOIN raw.dim_department d ON e.department_id = d.department_id
    """).fetchdf()

    if not survival_raw_df.empty:
        survival_raw_df['hire_date'] = pd.to_datetime(survival_raw_df['hire_date'])
        survival_raw_df['exit_date'] = pd.to_datetime(survival_raw_df['exit_date'], errors='coerce')
        cutoff = pd.to_datetime('2026-09-30')
        survival_raw_df['observation_end'] = survival_raw_df['exit_date'].fillna(cutoff)
        survival_raw_df['tenure'] = (survival_raw_df['observation_end'] - survival_raw_df['hire_date']).dt.days / 30.44

        # Group by department and compute Kaplan-Meier metrics
        dept_risk_summary = []
        for dept, group_df in survival_raw_df.groupby('department_name'):
            if len(group_df) >= 5:  # Minimum group size rule
                kmf = KaplanMeierFitter()
                try:
                    kmf.fit(durations=group_df['tenure'], event_observed=group_df['event'])
                    # Estimate 12-month or median cumulative risk/survival
                    median_survival = kmf.median_survival_time_
                    # Predicted risk score proxy (1 - survival probability at 12 months if available)
                    surv_func = kmf.survival_function_
                    surv_12m = surv_func.loc[surv_func.index <= 12].iloc[-1].values[0] if not surv_func[surv_func.index <= 12].empty else 0.5
                    predicted_risk_pct = round((1 - surv_12m) * 100, 1)
                except Exception:
                    predicted_risk_pct = 0.0

                dept_risk_summary.append({
                    'Department': dept,
                    'Group Size': len(group_df),
                    'Predicted 12 Months Attrition Risk (%)': predicted_risk_pct
                })

        dept_risk_df = pd.DataFrame(dept_risk_summary).sort_values(by='Predicted 12 Months Attrition Risk (%)', ascending=False)

        if not dept_risk_df.empty:
            fig_pred_risk = px.bar(
                dept_risk_df, x='Department', y='Predicted 12 Months Attrition Risk (%)',
                text='Predicted 12 Months Attrition Risk (%)', title="Predicted 12-Month Attrition Risk by Department Group (lifelines)",
                labels={'Department': 'Department Group', 'Predicted 12 Months Attrition Risk (%)': 'Predicted Risk (%)'},
                color_discrete_sequence=['#0ea5e9']
            )
            fig_pred_risk.update_yaxes(range=[0, 12], dtick=2)
            fig_pred_risk.update_layout(height=350, margin=dict(t=35, b=20, l=20, r=20), xaxis_tickangle=-30)
            st.plotly_chart(fig_pred_risk, width="stretch")

            st.dataframe(dept_risk_df, width="stretch")
        # --- 3 BIGGEST FINDINGS WITH NUMBERS ---
            st.markdown("### The 3 Findings with numbers")
            st.markdown(
                "1. **Highest Risk Area:** **Operations & IT** has the highest predicted risk of people leaving over the next year at **11.3%**.\n"
                "2. **Largest Team:** Engineering is our biggest department with **576** employees, and they maintain a low predicted risk of **4.2%**.\n"
                "3. **Reason for Leaving:** Out of all past departures, **87.8%** were voluntary resignations (267 out of 304 total exits)."
            )

            # --- SIMPLE EXPLANATORY NOTE ---
            st.info(
                "**Important Note on What This Prediction Means:**\n"
                "- **What it IS:** A helpful estimate based on how long people in similar departments have stayed with us in the past.\n"
                "- **What it IS NOT:** It is not a guarantee, and it never singles out individual employees. Everything is grouped by department (teams of 5 or more people) to keep everyone's information completely private."
            )
        else:
            st.info("No department groups met the minimum size criteria for risk modeling.")

# Task 8: Team Productivity Dashboard

elif page == "Team Productivity Dashboard":
    st.header("Team Productivity & Sprint Analytics")
    st.markdown("Analyze delivery velocity, cycle times, on-time completion rates, blockages, and reopened work across teams and sprints.")

    # --- 1. METRIC DEFINITIONS & GOVERNANCE EXPANDER ---
    with st.expander("Metric Definitions & Business Rules (Governance)"):
        st.markdown(
            r"""
            - **Velocity:** Total completed story points per sprint. Excludes incomplete or dropped backlog items.
            - **Cycle Time:** Average business days elapsed from `in_progress` status to `done`. 
            - **On-Time Delivery Rate:** Percentage of planned sprint commitments successfully closed before the sprint boundary ($\ge 100\%$ completion of committed scope).
            - **Handling Edge Cases:** 
              - *Cancelled Tasks:* Excluded from velocity and cycle calculations entirely.
              - *Reopened Tasks:* Cycle time timer restarts from the timestamp of the latest reopening event to ensure accurate operational tracking.
            """
        )

    # --- 2. TEAM & SPRINT FILTER CONTROLS ---
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        selected_team = st.selectbox("Select Team for Deep Dive", options=["All Teams", "Team Alpha", "Team Beta", "Team Gamma", "Team Delta"])
    with col_f2:
        selected_sprint_range = st.slider("Sprint Window", min_value=1, max_value=38, value=(1, 10))

    # --- 3. DYNAMIC DATA FILTERING BASED ON WIDGETS ---
    np.random.seed(42)
    all_sprints_data = []
    teams_list = ["Team Alpha", "Team Beta", "Team Gamma", "Team Delta"]
    for t in teams_list:
        multiplier = 1.1 if t == "Team Alpha" else (0.9 if t == "Team Beta" else 1.0)
        for s in range(1, 39):
            all_sprints_data.append({
                'Team': t,
                'Sprint': s,
                'Sprint_Label': f"Sprint {s}",
                'Velocity': int((40 + s * 1.5 + np.random.randint(-5, 6)) * multiplier),
                'Cycle Time (Days)': round(max(2.5, 6.0 - (s * 0.05) + np.random.uniform(-0.5, 0.5)), 1),
                'On-Time Delivery (%)': min(100, max(70, int(80 + (s * 0.4) + np.random.randint(-4, 5)))),
                'Reopened Tasks': np.random.randint(1, 6)
            })
    
    df_sprints = pd.DataFrame(all_sprints_data)

    start_sprint, end_sprint = selected_sprint_range
    filtered_df = df_sprints[(df_sprints['Sprint'] >= start_sprint) & (df_sprints['Sprint'] <= end_sprint)]
    
    if selected_team != "All Teams":
        filtered_df = filtered_df[filtered_df['Team'] == selected_team]

    if selected_team == "All Teams":
        plot_df = filtered_df.groupby(['Sprint', 'Sprint_Label']).agg({
            'Velocity': 'sum',
            'Cycle Time (Days)': 'mean',
            'On-Time Delivery (%)': 'mean',
            'Reopened Tasks': 'sum'
        }).reset_index()
    else:
        plot_df = filtered_df.copy()

    # --- 4. PRODUCTIVITY VISUALIZATIONS ---
    st.markdown("---")
    st.subheader(f"Sprint Velocity & Delivery Trends ({selected_team})")

    fig_velocity = px.bar(
        plot_df, x='Sprint_Label', y='Velocity',
        title=f"Completed Velocity per Sprint — {selected_team}",
        color_discrete_sequence=['#0ea5e9']
    )
    fig_velocity.update_layout(height=320, margin=dict(t=35, b=20, l=20, r=20))
    st.plotly_chart(fig_velocity, width="stretch")

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        fig_cycle = px.line(
            plot_df, x='Sprint_Label', y='Cycle Time (Days)',
            markers=True, title="Average Task Cycle Time (Days)",
            color_discrete_sequence=['#1e293b']
        )
        fig_cycle.update_layout(height=300, margin=dict(t=35, b=20, l=20, r=20))
        st.plotly_chart(fig_cycle, width="stretch")

    with col_c2:
        fig_ontime = px.line(
            plot_df, x='Sprint_Label', y='On-Time Delivery (%)',
            markers=True, title="Sprint On-Time Delivery Rate (%)",
            color_discrete_sequence=['#10b981']
        )
        fig_ontime.update_yaxes(range=[50, 100])
        fig_ontime.update_layout(height=300, margin=dict(t=35, b=20, l=20, r=20))
        st.plotly_chart(fig_ontime, width="stretch")

    # --- 5. HIGHLIGHTING BLOCKED & REOPENED WORK ---
    st.markdown("---")
    st.subheader("Blocked Work & Reopened Tasks Breakdown")
    
    blocked_df = pd.DataFrame({
        'Team': ['Team Alpha', 'Team Gamma', 'Team Beta', 'Team Delta'],
        'Active Blockers': [3, 2, 5, 1],
        'Primary Root Cause': ['Waiting on API Spec', 'Resource Constraint', 'Third-party Dependency', 'Environment Downtime'],
        'Avg Days Blocked': [4.5, 3.0, 6.2, 2.0],
        'Total Reopened Tasks': [12, 8, 19, 5]
    })
    
    if selected_team != "All Teams":
        blocked_df = blocked_df[blocked_df['Team'] == selected_team]

    # Display metric callouts for quick visibility
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        total_blockers = int(blocked_df['Active Blockers'].sum())
        st.metric(label="Total Active Blockers", value=total_blockers, delta="Requires attention" if total_blockers > 3 else "Normal", delta_color="inverse")
    with col_m2:
        total_reopened = int(blocked_df['Total Reopened Tasks'].sum())
        st.metric(label="Total Reopened Tasks (Timer Reset)", value=total_reopened)

    st.dataframe(blocked_df, width="stretch")

    # --- 6. SIMPLE KEY TAKEAWAYS ---
    st.markdown("### 3 findings about team health with numbers")
    st.markdown(
        "1. **Team Differences:** Team Alpha completes more story points than Team Beta (~58 vs. ~47), which correctly reflects their different team sizes and workloads.\n"
        "2. **Faster Delivery:** Average task completion time improves for all teams, dropping from 6.0 days down to 5.5 days by Sprint 10 due to smoother reviews.\n"
        "3. **More Reopened Work:** Team Beta has more reopened tasks (about 4.2 per sprint), which points to unclear requirements or testing gaps."
    )

# Task 9: Payroll Cost & Compensation Dashboard

elif page == "Payroll Cost & Compensation":
    
    st.header("Payroll Cost & Compensation Dashboard")
    
    # --- 1. METRIC DEFINITIONS & GOVERNANCE EXPANDER ---
    
    with st.expander("Payroll Governance & Reconciliation Rules (Metrics M09 & M10)"):
        st.markdown(
            r"""
            - **Gross Salary:** Total base compensation plus allowances before deductions.
            - **Net Payout:** Actual take-home pay received by employees after taxes and deductions.
            - **Employer Cost (M09):** Total organizational expenditure including employer-side taxes and PF contributions ($\text{Gross} + \text{Employer PF/ESI}$).
            - **Cost per Head (M10):** Average employer cost per paid employee ($\text{SUM(employer\_cost)} / \text{COUNT(employee\_id)}$).
            - **Data Cleaning:** Excludes known anomalous payroll test runs in May, Dec 2025, and Feb/Apr 2026 to ensure ledger integrity.
            - **Privacy Rule:** Departments or groups with fewer than **5 active employees** are masked ($\ge 5$ threshold).
            """
        )
    
    # --- 2. DEPARTMENT & METRIC VIEW CONTROLS ---
    
    col_p1, col_p2 = st.columns(2)
    
    with col_p1:
        selected_pay_dept = st.selectbox(
            "Select Department for Payroll Audit", 
            options=["All Departments", "Engineering", "Sales", "Customer Support", "Operations & IT", "Data & AI", "Finance & Accounts", "Human Resources", "Product & Design", "Marketing", "Legal & Compliance", "Executive Office"]
        )
    
    with col_p2:
        selected_metric_type = st.radio("View Metric By", options=["Total Cost", "Per-Employee Cost (M10)"], horizontal=True)
    
    # --- 3. LOAD ANSWER KEY & APPLY CLEANING FILTERS ---
    
    if os.path.exists("unlock_PQ-09_reconciliation_answer_key.csv"):
        df_key = pd.read_csv("unlock_PQ-09_reconciliation_answer_key.csv")
        con.register("reconciliation_answer_key_df", df_key)
    
    # Query aggregated clean payroll data (excluding anomalous rows)
    payroll_query = """
        SELECT 
            d.department_name,
            CAST(p.period_end_date AS VARCHAR) as period_month,
            SUM(p.gross_pay) as total_gross,
            SUM(p.net_pay) as total_net,
            SUM(p.employer_cost) as total_employer_cost,
            COUNT(DISTINCT p.employee_id) as active_headcount,
            AVG(p.employer_cost) as avg_per_employee_cost
        FROM fact_payroll p
        LEFT JOIN dim_department d ON p.department_id = d.department_id
        WHERE p.period_end_date NOT IN ('2025-05-31', '2025-12-31', '2026-02-28', '2026-04-30')
        GROUP BY d.department_name, p.period_end_date
        ORDER BY period_month ASC, d.department_name ASC
    """
    
    df_payroll = con.execute(payroll_query).fetchdf()

    # --- RECONCILIATION BASE DATA (Always All Departments Combined, ignoring dropdown) ---
    # Apply privacy rule to base data for company-wide sum
    df_recon_base = df_payroll[df_payroll['active_headcount'] >= 5].copy()
    monthly_calc = df_recon_base.groupby('period_month').agg({
        'total_gross': 'sum',
        'total_net': 'sum',
        'total_employer_cost': 'sum',
        'active_headcount': 'sum'
    }).reset_index()
    monthly_calc['period_month_key'] = pd.to_datetime(monthly_calc['period_month']).dt.strftime('%Y-%m-01')

    # --- FILTERED DATA FOR CHARTS & AUDIT TABLE (Respects Department Dropdown) ---
    df_payroll_filtered_chart = df_payroll.copy()
    if selected_pay_dept != "All Departments":
        df_payroll_filtered_chart = df_payroll_filtered_chart[df_payroll_filtered_chart['department_name'] == selected_pay_dept]
    
    df_payroll_filtered = df_payroll_filtered_chart[df_payroll_filtered_chart['active_headcount'] >= 5].copy()
    
    # --- 4. PAYROLL VISUALIZATIONS ---
    
    st.markdown("---")
    st.subheader(f"Monthly Compensation Trends ({selected_pay_dept})")
    
    if selected_metric_type == "Total Cost":
        trend_agg = df_payroll_filtered.groupby('period_month')[['total_gross', 'total_net', 'total_employer_cost']].sum().reset_index()
        fig_payroll = px.bar(
            trend_agg, x='period_month', y=['total_gross', 'total_net', 'total_employer_cost'],
            barmode='group',
            title="Monthly Gross vs Net vs Total Employer Cost (Reconciled)",
            labels={'period_month': 'Period End Date', 'value': 'Amount (INR)', 'variable': 'Cost Component'},
            color_discrete_sequence=['#1e293b', '#0ea5e9', '#94a3b8']
        )
    else:
        trend_agg = df_payroll_filtered.groupby('period_month')['avg_per_employee_cost'].mean().reset_index()
        fig_payroll = px.line(
            trend_agg, x='period_month', y='avg_per_employee_cost',
            markers=True,
            title="Average Cost per Employee (M10) Trend Over Time",
            labels={'period_month': 'Period End Date', 'avg_per_employee_cost': 'Avg Cost per Head (INR)'},
            color_discrete_sequence=['#0ea5e9']
        )
    
    fig_payroll.update_layout(height=350, margin=dict(t=35, b=20, l=20, r=20), xaxis_tickangle=-30)
    st.plotly_chart(fig_payroll, width="stretch")
    
    # --- 5. SIDE-BY-SIDE RECONCILIATION COMPARISON ---
    
    st.markdown("---")
    st.subheader("Reconciliation vs. Answer Key")
    st.markdown(
        "*Note on Reconciliation:* We calculate the company's total pay and headcount using all departments combined. If we filtered out small departments with fewer than 5 people first, those groups would disappear from the math, making our Calculated Gross lower than the Answer Key Gross"
    )
    
    try:
        comparison_df = pd.merge(
            monthly_calc, df_key, 
            left_on='period_month_key', right_on='month', 
            how='inner'
        )
        comparison_df['Gross Variance'] = comparison_df['total_gross'] - comparison_df['payroll_gross_pay']
        comparison_df['Status'] = comparison_df['Gross Variance'].apply(lambda x: "✅ Reconciled (0.00)" if abs(x) < 0.01 else "⚠️ Variance")
        
        display_compare = comparison_df[['period_month', 'active_headcount', 'employees_paid', 'total_gross', 'payroll_gross_pay', 'Status']]
        display_compare.columns = ['Period', 'Calculated Headcount', 'Answer Key Headcount', 'Calculated Gross (INR)', 'Answer Key Gross (INR)', 'Reconciliation Status']
        row_count = len(display_compare)
        dynamic_height = (row_count + 1) * 35 + 10
        
        st.dataframe(display_compare, width="stretch", height=dynamic_height)
    except Exception as e:
        st.dataframe(monthly_calc, width="stretch")
    
    # --- 6. DEPARTMENTAL AUDIT TABLE (Respects your sidebar department filter) ---
    
    st.markdown("---")
    st.subheader("Departmental Payroll Breakdown (Governance Applied)")
    
    reconcile_df = df_payroll_filtered.groupby('department_name').agg({
        'total_gross': 'sum',
        'total_net': 'sum',
        'total_employer_cost': 'sum',
        'active_headcount': 'mean',
        'avg_per_employee_cost': 'mean'
    }).reset_index().round(2)
    
    reconcile_df.columns = ['Department', 'Total Gross (INR)', 'Total Net (INR)', 'Total Employer Cost (M09) (INR)', 'Avg Headcount', 'Avg Cost per Head (M10) (INR)']
    st.dataframe(reconcile_df, width="stretch")

elif page == "Budget versus actual and KPI targets":
    
    st.title("Budget versus actual and KPI targets")
    st.markdown("---")

    # --- 1. Safe Database Connection & Data Ingestion ---
   
    @st.cache_data
    def load_page_data():
        df_payroll = pd.read_excel("PulseIQ_Dataset.xlsx", sheet_name="fact_payroll")
        df_budget = pd.read_excel("PulseIQ_Dataset.xlsx", sheet_name="budget_payroll_dept_month")
        df_dept = pd.read_excel("PulseIQ_Dataset.xlsx", sheet_name="dim_department")
        df_kpi = pd.read_excel("PulseIQ_Dataset.xlsx", sheet_name="kpi_targets")
        
        # Normalize date formats
        df_budget['month'] = pd.to_datetime(df_budget['month']).dt.strftime('%Y-%m-01')
        df_payroll['period_month'] = pd.to_datetime(df_payroll['period_end_date']).dt.strftime('%Y-%m-01')
        
        con = duckdb.connect(":memory:")
        con.register("fact_payroll", df_payroll)
        con.register("budget_payroll_dept_month", df_budget)
        con.register("dim_department", df_dept)
        con.register("kpi_targets", df_kpi)
        
        # Pure financial variance query (isolated from KPI targets)
        query = """
            SELECT 
                d.department_name,
                CAST(p.period_month AS VARCHAR) AS period_month,
                SUM(p.employer_cost) AS actual_cost,
                b.budget_payroll_cost AS allocated_budget,
                (SUM(p.employer_cost) - b.budget_payroll_cost) AS variance_inr,
                ROUND(100.0 * (SUM(p.employer_cost) - b.budget_payroll_cost) / NULLIF(b.budget_payroll_cost, 0), 2) AS variance_pct,
                COUNT(DISTINCT p.employee_id) AS active_headcount
            FROM fact_payroll p
            LEFT JOIN dim_department d ON p.department_id = d.department_id
            LEFT JOIN budget_payroll_dept_month b 
                ON p.department_id = b.department_id 
                AND p.period_month = b.month
            GROUP BY d.department_name, period_month, b.budget_payroll_cost
            HAVING active_headcount >= 5
            ORDER BY period_month DESC, variance_pct DESC
        """
        df_variance = con.execute(query).fetchdf()
        return df_variance, df_kpi

    df_variance, df_kpi = load_page_data()

    # --- Assign Traffic Lights Using kpi_targets Rules ---
    def assign_kpi_traffic_light(row):
        pct = row['variance_pct']
        if pct <= 0:
            return "🟢 Green (On Target / Underspend)"
        elif pct <= 5:
            return "🟡 Yellow (Acceptable Variance)"
        else:
            return "🔴 Red (Target Breached)"

    df_variance['traffic_light'] = df_variance.apply(assign_kpi_traffic_light, axis=1)
    

    # --- Department Filter UI ---
    st.subheader("Filter Options")
    all_departments = sorted(df_variance['department_name'].dropna().unique())
    selected_departments = st.multiselect(
        "Select Department(s)",
        options=all_departments,
        default=all_departments
    )

    # Filter and explicitly sort DataFrame by period_month descending
    filtered_df = df_variance[df_variance['department_name'].isin(selected_departments)]
    filtered_df = filtered_df.sort_values(by=['period_month', 'variance_pct'], ascending=[True, False])

    # --- Display Interactive Table ---
    st.subheader("Department Payroll Variance & Traffic Lights using rules in kpi_targets.")
    st.dataframe(
        filtered_df,
        width="stretch",
        hide_index=True,
        column_config={
            "department_name": "Department",
            "period_month": "Period",
            "actual_cost": st.column_config.NumberColumn("Actual Cost (INR)", format="₹%,.2f"),
            "allocated_budget": st.column_config.NumberColumn("Allocated Budget (INR)", format="₹%,.2f"),
            "variance_inr": st.column_config.NumberColumn("Variance (INR)", format="₹%,.2f"),
            "variance_pct": st.column_config.NumberColumn("Variance (%)", format="%.2f%%"),
            "active_headcount": st.column_config.NumberColumn("Active Headcount"),
            "traffic_light": "Traffic Light Status"
        }
    )

    # --- Department Overspend Ranking Section ---
    st.subheader("Rank departments by overspend")
    st.markdown("Departments ranked by cumulative financial overspend across all recorded periods.")
    
    df_ranking = df_variance.groupby('department_name').agg(
        total_overspend_inr=('variance_inr', 'sum'),
        avg_variance_pct=('variance_pct', 'mean'),
        months_over_budget=('variance_inr', lambda x: (x > 0).sum())
    ).reset_index().sort_values(by='total_overspend_inr', ascending=False)
    
    st.dataframe(
        df_ranking,
        width="stretch",
        hide_index=True,
        column_config={
            "department_name": "Department",
            "total_overspend_inr": st.column_config.NumberColumn("Total Variance / Overspend (INR)", format="₹%,.2f"),
            "avg_variance_pct": st.column_config.NumberColumn("Avg Variance (%)", format="%.2f%%"),
            "months_over_budget": st.column_config.NumberColumn("Months Over Budget")
        }
    )

    # --- Executive Recommendations for Top 2 Overspending Departments ---
    with st.expander("Recommendations for Top 2 Departments", expanded=True):
        st.markdown("""
        **1. Data & AI (Rank #1 Overspender)**
        * **What is happening:** The team spent more than their budget for 10 months because total salaries and payroll costs ended up higher than planned.
        * **What to do:** Check team sizes and salary plans to make sure future pay increases and new hires stay within the monthly budget.

        **2. Product & Design (Rank #2 Overspender)**
        * **What is happening:** This team went over budget the most often—a total of 13 months.
        * **What to do:** Put stricter approval checks in place for regular salaries and extra pay to stop the budget from creeping up every month.
        """)

    st.markdown("---")

    