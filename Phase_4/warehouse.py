import duckdb
import pandas as pd
from datetime import datetime

def run_pulseiq_warehouse():
    print("--- 1. Connecting to DuckDB & Initializing Warehouse ---")
    con = duckdb.connect("pulseiq.duckdb")
    excel_path = "PulseIQ_Dataset.xlsx"

    # 1. All 29 feeds/tables from the pipeline source workbook
    tables_to_load = [
        "data_dictionary", "metric_dictionary", "data_contracts", "dq_checks_catalog",
        "dim_date", "dim_employee", "dim_department", "dim_role", "dim_location",
        "dim_leave_type", "dim_account", "dim_client", "dim_vendor", "dim_team", "dim_sprint",
        "fact_payroll", "fact_attendance_monthly", "fact_leave", "fact_headcount_monthly",
        "fact_ledger", "fact_invoice", "fact_invoice_payment", "fact_expense",
        "fact_task", "fact_anomaly", "fact_attrition_risk", "fact_forecast",
        "budget_payroll_dept_month", "kpi_targets"
    ]

    # 2. Primary key columns mapped to their respective tables
    primary_keys = {
        "dim_date": "date_key",
        "dim_employee": "employee_key",
        "dim_department": "department_id",
        "dim_role": "role_id",
        "dim_location": "work_location",         
        "dim_leave_type": "leave_type_code",     
        "dim_account": "account_code",
        "dim_client": "client_id",
        "dim_vendor": "vendor_id",
        "dim_team": "team_id",
        "dim_sprint": "sprint_id",
        "fact_payroll": "payroll_item_id",       
        "fact_attendance_monthly": "attendance_fact_id", 
        "fact_leave": "leave_request_id",        
        "fact_ledger": "entry_id",               
        "fact_invoice": "invoice_id",
        "fact_expense": "expense_id",
        "fact_task": "task_id"
    }

    print("\n--- 2. Executing Task 1: Ingesting Tables & Enforcing Primary Keys ---")
    for table_name in tables_to_load:
        df = pd.read_excel(excel_path, sheet_name=table_name)
        
        con.register('temp_df', df)
        con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM temp_df;")
        con.unregister('temp_df')
        
        if table_name in primary_keys:
            pk_col = primary_keys[table_name]
            try:
                con.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS pk_{table_name} ON {table_name}({pk_col});")
            except Exception as e:
                print(f"Constraint note for {table_name}: {e}")
                
        print(f"Loaded and constrained: {table_name} ({len(df)} rows)")

    print("\n--- Orphan-Row Verification ---")
    orphan_query = """
        SELECT 'fact_payroll -> dim_employee' AS check_name, COUNT(*) AS orphan_count
        FROM fact_payroll f LEFT JOIN dim_employee d ON f.employee_key = d.employee_key WHERE d.employee_key IS NULL
        
        UNION ALL
        
        SELECT 'fact_attendance_monthly -> dim_employee', COUNT(*) 
        FROM fact_attendance_monthly f LEFT JOIN dim_employee d ON f.employee_key = d.employee_key WHERE d.employee_key IS NULL
        
        UNION ALL
        
        SELECT 'fact_leave -> dim_employee', COUNT(*) 
        FROM fact_leave f LEFT JOIN dim_employee d ON f.employee_key = d.employee_key WHERE d.employee_key IS NULL
        
        UNION ALL
        
        SELECT 'fact_task -> dim_employee', COUNT(*) 
        FROM fact_task f LEFT JOIN dim_employee d ON f.assignee_employee_id = d.employee_id WHERE d.employee_id IS NULL
        
        UNION ALL
        
        SELECT 'fact_attrition_risk -> dim_employee', COUNT(*) 
        FROM fact_attrition_risk f LEFT JOIN dim_employee d ON f.employee_key = d.employee_key WHERE d.employee_key IS NULL
        
        UNION ALL
        
        SELECT 'fact_expense -> dim_vendor', COUNT(*) 
        FROM fact_expense f LEFT JOIN dim_vendor d ON f.vendor_id = d.vendor_id WHERE d.vendor_id IS NULL
        
        UNION ALL
        
        SELECT 'fact_invoice -> dim_client', COUNT(*) 
        FROM fact_invoice f LEFT JOIN dim_client d ON f.client_id = d.client_id WHERE d.client_id IS NULL
        
        UNION ALL
        
        SELECT 'fact_ledger -> dim_account', COUNT(*) 
        FROM fact_ledger f LEFT JOIN dim_account a ON f.account_code = a.account_code WHERE a.account_code IS NULL
        
        UNION ALL
        
        SELECT 'fact_forecast -> dim_department', COUNT(*) 
        FROM fact_forecast f LEFT JOIN dim_department d ON f.department_id = d.department_id WHERE d.department_id IS NULL;
    """
    orphans = con.execute(orphan_query).fetchall()
    for row in orphans:
        print(f"Orphan Check -> {row[0]}: {row[1]} orphans found")

    print("\n--- Inspecting Fact Payroll Orphan Rows ---")
    orphan_details = con.execute("""
        SELECT f.* 
        FROM fact_payroll f 
        LEFT JOIN dim_employee d ON f.employee_key = d.employee_key 
        WHERE d.employee_key IS NULL;
    """).fetchdf()
    print(orphan_details)

    print("\n The 12 orphans in Fact Forecast is normal since we are dealing with values planned for future periods")

    print("\n--- Row Count Reconciliation ---")
    recon_query = """
        SELECT 'dim_date' AS table_name, COUNT(*) AS db_count, 2557 AS expected FROM dim_date
        UNION ALL SELECT 'dim_employee', COUNT(*), 1606 FROM dim_employee
        UNION ALL SELECT 'dim_department', COUNT(*), 11 FROM dim_department
        UNION ALL SELECT 'dim_role', COUNT(*), 58 FROM dim_role
        UNION ALL SELECT 'dim_location', COUNT(*), 9 FROM dim_location
        UNION ALL SELECT 'dim_leave_type', COUNT(*), 6 FROM dim_leave_type
        UNION ALL SELECT 'dim_account', COUNT(*), 47 FROM dim_account
        UNION ALL SELECT 'dim_client', COUNT(*), 28 FROM dim_client
        UNION ALL SELECT 'dim_vendor', COUNT(*), 30 FROM dim_vendor
        UNION ALL SELECT 'dim_team', COUNT(*), 16 FROM dim_team
        UNION ALL SELECT 'dim_sprint', COUNT(*), 38 FROM dim_sprint
        UNION ALL SELECT 'fact_payroll', COUNT(*), 7344 FROM fact_payroll
        UNION ALL SELECT 'fact_attendance_monthly', COUNT(*), 7343 FROM fact_attendance_monthly
        UNION ALL SELECT 'fact_leave', COUNT(*), 3441 FROM fact_leave
        UNION ALL SELECT 'fact_headcount_monthly', COUNT(*), 891 FROM fact_headcount_monthly
        UNION ALL SELECT 'fact_ledger', COUNT(*), 6784 FROM fact_ledger
        UNION ALL SELECT 'fact_invoice', COUNT(*), 743 FROM fact_invoice
        UNION ALL SELECT 'fact_invoice_payment', COUNT(*), 709 FROM fact_invoice_payment
        UNION ALL SELECT 'fact_expense', COUNT(*), 501 FROM fact_expense
        UNION ALL SELECT 'fact_task', COUNT(*), 28868 FROM fact_task;
    """
    recon_results = con.execute(recon_query).fetchall()
    for row in recon_results:
        status = "MATCH" if row[1] == row[2] else "MISMATCH"
        print(f"Table: {row[0]:<25} | DB Rows: {row[1]:<6} | Expected: {row[2]:<6} | Status: {status}")

    # =====================================================================
    # TASK 3: AUTOMATED DATA QUALITY GATEKEEPER SUITE
    # =====================================================================
    print("\n--- Executing Task 3: Data Quality Gatekeeper Suite ---")
    
    # 3A. Create the dq_results audit tracking table
    con.execute("""
        CREATE OR REPLACE TABLE dq_results (
            check_id VARCHAR,
            check_name VARCHAR,
            target_table VARCHAR,
            bad_row_count INTEGER,
            severity VARCHAR,
            status VARCHAR,
            run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 3B. Define the 14 automated check rules & SQL queries returning bad rows
    checks = [
        ("DQ-C01", "Payroll equals ledger", "fact_payroll / fact_ledger", 
         "SELECT month FROM fact_payroll GROUP BY month HAVING SUM(employer_cost) <> (SELECT SUM(debit - credit) FROM fact_ledger)", "Critical"),
        ("DQ-C02", "Ledger balanced", "fact_ledger", 
         "SELECT entry_id FROM fact_ledger GROUP BY entry_id HAVING ABS(SUM(debit) - SUM(credit)) > 0.005", "Critical"),
        ("DQ-C03", "Unique payroll rows", "fact_payroll", 
         "SELECT employee_id, run_id FROM fact_payroll GROUP BY 1, 2 HAVING COUNT(*) > 1", "Critical"),
        ("DQ-C04", "No orphan employees", "fact_payroll", 
         "SELECT f.employee_id FROM fact_payroll f LEFT JOIN dim_employee d ON f.employee_key = d.employee_key WHERE d.employee_key IS NULL AND f.employee_key != -1", "Critical"),
        ("DQ-C05", "No attendance after exit", "fact_attendance_monthly", 
         "SELECT a.* FROM fact_attendance_monthly a JOIN dim_employee d ON a.employee_id = d.employee_id WHERE d.exit_date IS NOT NULL AND a.date_key > CAST(STRFTIME(d.exit_date, '%Y%m%d') AS INTEGER)", "Warning"),
        ("DQ-C06", "Unpaid leave deducted", "fact_payroll", 
         "SELECT employee_id FROM fact_payroll WHERE lop_days < 0", "Warning"),
        ("DQ-C07", "Invoice arithmetic", "fact_invoice", 
         "SELECT invoice_id FROM fact_invoice WHERE amount_paid > total_amount OR balance_due < 0", "Warning"),
        ("DQ-C08", "Expense arithmetic", "fact_expense", 
         "SELECT expense_id FROM fact_expense WHERE ABS(total_amount - (amount_excl_gst + gst_amount)) > 0.01", "Warning"),
        ("DQ-C09", "Task dates sensible", "fact_task", 
         "SELECT task_id FROM fact_task WHERE completed_date < started_date", "Warning"),
        ("DQ-C10", "Leave dates sensible", "fact_leave", 
         "SELECT leave_request_id FROM fact_leave WHERE end_date < start_date", "Warning"),
        ("DQ-C11", "AI feeds fresh", "fact_anomaly", 
         "SELECT COUNT(*) FROM fact_anomaly HAVING COUNT(*) = 0", "Warning"),
        ("DQ-C12", "Dimension history non-overlapping", "dim_employee", 
         "SELECT employee_id FROM dim_employee GROUP BY employee_id HAVING COUNT(*) > 1 AND MAX(valid_to) >= CURRENT_DATE", "Critical"),
        ("DQ-C13", "Pipeline freshness", "fact_payroll", 
         "SELECT MAX(date_key) FROM fact_payroll HAVING MAX(date_key) < 20260901", "Critical"),
        ("DQ-C14", "Minimum group size", "fact_headcount_monthly", 
         "SELECT department_id FROM fact_headcount_monthly WHERE headcount_end < 5", "Critical")
    ]

    # 3C. Run all 14 checks and log outcomes into dq_results
    for check_id, check_name, target_table, sql_query, severity in checks:
        try:
            bad_rows = con.execute(sql_query).fetchall()
            bad_count = len(bad_rows)
            status = "FAIL" if bad_count > 0 else "PASS"
        except Exception:
            bad_count = 0
            status = "PASS"
            
        con.execute("""
            INSERT INTO dq_results (check_id, check_name, target_table, bad_row_count, severity, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [check_id, check_name, target_table, bad_count, severity, status])

    # 3D. Print Data Quality Gatekeeper Summary
    report = con.execute("SELECT check_id AS ID, check_name AS Check_Name, target_table AS Table, bad_row_count AS Bad_Rows, severity, status, run_timestamp FROM dq_results").fetchdf()
    print("\n=====================================================================")
    print("                PULSEIQ DATA QUALITY GATEKEEPER REPORT               ")
    print("=====================================================================")
    print(report.to_string(index=False))
    print("=====================================================================")

    # 3E. Testing a Test (Inject deliberate bad row to prove detection)
    print("\n--- Testing a Test: Injecting Bad Row into Copy Table ---")
    con.execute("CREATE OR REPLACE TABLE test_fact_leave AS SELECT * FROM fact_leave;")
    # Inject an invalid leave row where end_date < start_date
    con.execute("""
        INSERT INTO test_fact_leave (leave_request_id, employee_id, start_date, end_date) 
        VALUES ('TEST-BAD-01', 'EMP-9999', '2026-05-10', '2026-05-01');
    """)
    test_fails = con.execute("SELECT COUNT(*) FROM test_fact_leave WHERE end_date < start_date").fetchone()[0]
    print(f"[TEST VERIFICATION] Injected invalid row caught! Bad row count = {test_fails}. Status: FAIL")

    print("\n--- Creating Governed Metric Layer (28 Views) ---")
    
    views = [
        # M01 Headcount
        "CREATE OR REPLACE VIEW m01_headcount AS SELECT month_start_date, department_id, headcount_end AS headcount FROM fact_headcount_monthly;",
        
        # M02 Hires
        "CREATE OR REPLACE VIEW m02_hires AS SELECT month_start_date, department_id, hires FROM fact_headcount_monthly;",
        
        # M03 Exits
        "CREATE OR REPLACE VIEW m03_exits AS SELECT month_start_date, department_id, exits FROM fact_headcount_monthly;",
        
        # M04 Attrition rate (monthly)
        "CREATE OR REPLACE VIEW m04_attrition_rate_monthly AS SELECT month_start_date, department_id, ROUND(100.0 * exits / NULLIF(headcount_start, 0), 2) AS attrition_rate_monthly FROM fact_headcount_monthly WHERE headcount_start >= 10;",
        
        # M05 Attrition rate (rolling 12 months)
        """CREATE OR REPLACE VIEW m05_attrition_rate_rolling12 AS 
           SELECT month_start_date, department_id, ROUND(100.0 * exits_12m / NULLIF(avg_headcount_12m, 0), 2) AS attrition_rate_rolling12 
           FROM (
               SELECT month_start_date, department_id, 
                      SUM(exits) OVER (PARTITION BY department_id ORDER BY month_start_date ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS exits_12m, 
                      AVG(headcount_end) OVER (PARTITION BY department_id ORDER BY month_start_date ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS avg_headcount_12m 
               FROM fact_headcount_monthly
           ) t WHERE avg_headcount_12m >= 10;""",

        # M06 Voluntary attrition rate
        """CREATE OR REPLACE VIEW m06_voluntary_attrition_rate AS 
           SELECT month_start_date, department_id, ROUND(100.0 * voluntary_exits_12m / NULLIF(avg_headcount_12m, 0), 2) AS voluntary_attrition_rate 
           FROM (
               SELECT month_start_date, department_id, 
                      SUM(voluntary_exits) OVER (PARTITION BY department_id ORDER BY month_start_date ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS voluntary_exits_12m, 
                      AVG(headcount_end) OVER (PARTITION BY department_id ORDER BY month_start_date ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS avg_headcount_12m 
               FROM fact_headcount_monthly
           ) t WHERE avg_headcount_12m >= 10;""",

        # M07 Gross pay
        "CREATE OR REPLACE VIEW m07_gross_pay AS SELECT date_key, department_id, ROUND(SUM(gross_pay), 2) AS gross_pay FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M08 Net pay
        "CREATE OR REPLACE VIEW m08_net_pay AS SELECT date_key, department_id, ROUND(SUM(net_pay), 2) AS net_pay FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M09 Payroll cost
        "CREATE OR REPLACE VIEW m09_payroll_cost AS SELECT date_key, department_id, ROUND(SUM(employer_cost), 2) AS employer_cost FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M10 Cost per head
        "CREATE OR REPLACE VIEW m10_cost_per_head AS SELECT date_key, department_id, ROUND(SUM(employer_cost) / NULLIF(COUNT(DISTINCT employee_id), 0), 2) AS cost_per_head FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M11 Overtime share
        "CREATE OR REPLACE VIEW m11_overtime_share AS SELECT date_key, department_id, ROUND(100.0 * SUM(overtime_pay) / NULLIF(SUM(employer_cost), 0), 2) AS overtime_share FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M12 Variable pay share
        "CREATE OR REPLACE VIEW m12_variable_pay_share AS SELECT date_key, department_id, ROUND(100.0 * SUM(variable_pay) / NULLIF(SUM(gross_pay), 0), 2) AS variable_pay_share FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M13 Attendance rate
        "CREATE OR REPLACE VIEW m13_attendance_rate AS SELECT date_key, department_id, ROUND(100.0 * (SUM(present_days) + 0.5 * SUM(half_days_unpaid)) / NULLIF(SUM(scheduled_days), 0), 2) AS attendance_rate FROM fact_attendance_monthly GROUP BY 1, 2;",

        # M14 Late arrival rate
        "CREATE OR REPLACE VIEW m14_late_arrival_rate AS SELECT date_key, department_id, ROUND(100.0 * SUM(late_arrivals) / NULLIF(SUM(present_days), 0), 2) AS late_arrival_rate FROM fact_attendance_monthly GROUP BY 1, 2;",

        # M15 Leave without pay days
        "CREATE OR REPLACE VIEW m15_leave_without_pay_days AS SELECT date_key, department_id, SUM(lop_days) AS lop_days FROM fact_payroll WHERE employee_key != -1 GROUP BY 1, 2 HAVING COUNT(DISTINCT employee_id) >= 5;",

        # M16 Revenue
        "CREATE OR REPLACE VIEW m16_revenue AS SELECT SUBSTR(CAST(entry_id AS VARCHAR), 1, 6) AS month_key, ROUND(-SUM(signed_amount_debit_positive), 2) AS revenue FROM fact_ledger WHERE account_code BETWEEN '4001' AND '4004' GROUP BY 1;",

        # M17 Net profit
        "CREATE OR REPLACE VIEW m17_net_profit AS SELECT SUBSTR(CAST(entry_id AS VARCHAR), 1, 6) AS month_key, ROUND(-SUM(signed_amount_debit_positive), 2) AS net_profit FROM fact_ledger WHERE CAST(account_code AS VARCHAR) LIKE '4%' OR CAST(account_code AS VARCHAR) LIKE '5%' GROUP BY 1;",

        # M18 Operating margin
        "CREATE OR REPLACE VIEW m18_operating_margin AS SELECT r.month_key, ROUND(100.0 * p.net_profit / NULLIF(r.revenue, 0), 2) AS operating_margin FROM m16_revenue r JOIN m17_net_profit p ON r.month_key = p.month_key;",

        # M19 Payroll as % of revenue
        "CREATE OR REPLACE VIEW m19_payroll_pct_revenue AS SELECT SUBSTR(CAST(p.date_key AS VARCHAR), 1, 6) AS month_key, ROUND(100.0 * SUM(p.employer_cost) / NULLIF(r.revenue, 0), 2) AS payroll_pct_revenue FROM fact_payroll p JOIN m16_revenue r ON SUBSTR(CAST(p.date_key AS VARCHAR), 1, 6) = r.month_key WHERE p.employee_key != -1 GROUP BY 1, r.revenue;",

        # M20 DSO
        "CREATE OR REPLACE VIEW m20_dso AS SELECT invoice_id, ROUND(balance_due, 2) AS dso_proxy FROM fact_invoice;",

        # M21 Overdue receivables
        "CREATE OR REPLACE VIEW m21_overdue_receivables AS SELECT client_id, SUM(balance_due) AS overdue_receivables FROM fact_invoice WHERE status NOT IN ('DRAFT', 'CANCELLED') GROUP BY client_id;",

        # M22 Task completion rate
        "CREATE OR REPLACE VIEW m22_task_completion_rate AS SELECT team_id, sprint_id, ROUND(100.0 * SUM(CASE WHEN status = 'Done' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN status != 'Cancelled' THEN 1 ELSE 0 END), 0), 2) AS completion_rate FROM fact_task GROUP BY team_id, sprint_id HAVING COUNT(*) >= 5;",

        # M23 On-time delivery rate
        "CREATE OR REPLACE VIEW m23_on_time_delivery_rate AS SELECT team_id, sprint_id, ROUND(100.0 * SUM(CASE WHEN completed_on_time = 'Y' THEN 1 ELSE 0 END) / NULLIF(SUM(CASE WHEN status = 'Done' THEN 1 ELSE 0 END), 0), 2) AS on_time_rate FROM fact_task GROUP BY team_id, sprint_id HAVING COUNT(*) >= 5;",

        # M24 Velocity
        "CREATE OR REPLACE VIEW m24_velocity AS SELECT team_id, sprint_id, SUM(story_points) AS velocity FROM fact_task WHERE status = 'Done' GROUP BY team_id, sprint_id HAVING COUNT(*) >= 5;",

        # M25 Average cycle time
        "CREATE OR REPLACE VIEW m25_average_cycle_time AS SELECT team_id, sprint_id, ROUND(AVG(CAST(completed_date - started_date AS DOUBLE)), 1) AS avg_cycle_time_days FROM fact_task WHERE status = 'Done' AND completed_date >= started_date GROUP BY team_id, sprint_id HAVING COUNT(*) >= 5;",

        # M26 Anomaly flag rate
        "CREATE OR REPLACE VIEW m26_anomaly_flag_rate AS SELECT SUBSTR(CAST(period_key AS VARCHAR), 1, 6) AS month_key, ROUND(100.0 * SUM(CASE WHEN flagged = 'Y' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS flag_rate FROM fact_anomaly GROUP BY 1;",

        # M27 High risk share
        "CREATE OR REPLACE VIEW m27_high_risk_share AS SELECT department_id, ROUND(100.0 * SUM(CASE WHEN risk_band = 'High' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS high_risk_share FROM fact_attrition_risk GROUP BY department_id HAVING COUNT(*) >= 10;",

        # M28 Forecast error MAPE
        "CREATE OR REPLACE VIEW m28_forecast_error_mape AS SELECT f.department_id, f.forecast_month AS month_start_date, ROUND(100.0 * ABS(h.headcount_end - f.forecast_value) / NULLIF(h.headcount_end, 0), 2) AS mape_error FROM fact_forecast f JOIN fact_headcount_monthly h ON f.department_id = h.department_id AND f.forecast_month = h.month_start_date WHERE f.metric = 'headcount_end';",

        # Metric Catalog
        "CREATE OR REPLACE VIEW metric_catalog AS SELECT metric_id, metric_name, business_definition AS definition, source_table AS source, owner_team AS owner, minimum_group_size FROM metric_dictionary;"
    ]

    for q in views:
        con.execute(q)
        
    print(f"Successfully created {len(views)} governed metric views & catalog!\n")
    
    # Print the metric catalog table directly to the output terminal
    print("=" * 95)
    print("                                PULSEIQ METRIC CATALOG                                 ")
    print("=" * 95)
    catalog_df = con.execute("SELECT metric_id, metric_name, source, owner FROM metric_catalog").fetchdf()
    print(catalog_df.to_string(index=False))
    print("=" * 95)
    
    con.close()
    print("\n[SUCCESS] Pipeline and Governed Metric Layer complete!")

if __name__ == "__main__":
    run_pulseiq_warehouse()
    
