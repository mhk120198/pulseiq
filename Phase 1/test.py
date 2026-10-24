import os
import duckdb

# Path to your DuckDB database
DB_FILE = "pulseiq.duckdb"
OUTPUT_DIR = "metric_exports"

# Create output folder if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# List of all 28 metric views + metric_catalog
views_to_export = [
    "m01_headcount",
    "m02_hires",
    "m03_exits",
    "m04_attrition_rate_monthly",
    "m05_attrition_rate_rolling12",
    "m06_voluntary_attrition_rate",
    "m07_gross_pay",
    "m08_net_pay",
    "m09_payroll_cost",
    "m10_cost_per_head",
    "m11_overtime_share",
    "m12_variable_pay_share",
    "m13_attendance_rate",
    "m14_late_arrival_rate",
    "m15_leave_without_pay_days",
    "m16_revenue",
    "m17_net_profit",
    "m18_operating_margin",
    "m19_payroll_pct_revenue",
    "m20_dso",
    "m21_overdue_receivables",
    "m22_task_completion_rate",
    "m23_on_time_delivery_rate",
    "m24_velocity",
    "m25_average_cycle_time",
    "m26_anomaly_flag_rate",
    "m27_high_risk_share",
    "m28_forecast_error_mape",
    "metric_catalog"
]

# Connect to database in read-only mode to avoid locking issues
con = duckdb.connect(DB_FILE, read_only=True)

print(f"Exporting views to '{OUTPUT_DIR}/'...\n")

for view in views_to_export:
    csv_path = os.path.join(OUTPUT_DIR, f"{view}.csv")
    try:
        # Export view directly to CSV using DuckDB's native COPY command
        con.execute(f"COPY {view} TO '{csv_path}' (HEADER, DELIMITER ',');")
        print(f"✓ Exported {view}.csv")
    except Exception as e:
        print(f"✗ Failed to export {view}: {e}")

con.close()
print(f"\nDone! All files saved in the '{OUTPUT_DIR}' directory.")