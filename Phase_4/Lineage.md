# Task-19 lineage diagram for each metric: raw table, ETL, warehouse table, metric view, dashboard.

## M01 — Headcount
```mermaid
flowchart LR
    RAW["Raw Table<br/>PulseIQ_Dataset.xlsx (dim_employee, fact_headcount_monthly)"]
    ETL["ETL & Load<br/>etl.py -> load_to_duckdb.py"]
    WH["Warehouse Tables<br/>fact_headcount_monthly, dim_employee"]
    VIEW["Metric View<br/>m01_headcount"]
    OUT["API & Dashboard<br/>GET /metrics/M01 & app.py"]
    RAW --> ETL --> WH --> VIEW --> OUT
```

## M04 — Monthly Attrition Rate (%)
```mermaid
flowchart LR
    RAW["Raw Table<br/>PulseIQ_Dataset.xlsx (dim_employee, fact_headcount_monthly)"]
    ETL["ETL & Load<br/>etl.py -> load_to_duckdb.py"]
    WH["Warehouse Tables<br/>fact_headcount_monthly, dim_employee"]
    VIEW["Metric View<br/>m04_attrition_rate_monthly"]
    OUT["API & Dashboard<br/>GET /metrics/M04 & app.py"]
    RAW --> ETL --> WH --> VIEW --> OUT
```

## M09 — Employer Payroll Cost
```mermaid
flowchart LR
    RAW["Raw Table<br/>PulseIQ_Dataset.xlsx (fact_payroll)"]
    ETL["ETL & Load<br/>etl.py -> load_to_duckdb.py"]
    WH["Warehouse Table<br/>fact_payroll"]
    VIEW["Metric View<br/>m09_payroll_cost"]
    OUT["API & Dashboard<br/>GET /metrics/M09 & app.py"]
    RAW --> ETL --> WH --> VIEW --> OUT
```

## M16 — Revenue
```mermaid
flowchart LR
    RAW["Raw Table<br/>PulseIQ_Dataset.xlsx (fact_ledger, dim_account)"]
    ETL["ETL & Load<br/>etl.py -> load_to_duckdb.py"]
    WH["Warehouse Tables<br/>fact_ledger, dim_account"]
    VIEW["Metric View<br/>m16_revenue"]
    OUT["API & Dashboard<br/>GET /metrics/M16 & app.py"]
    RAW --> ETL --> WH --> VIEW --> OUT
```

## M22 — Task Completion Rate (%)
```mermaid
flowchart LR
    RAW["Raw Table<br/>PulseIQ_Dataset.xlsx (fact_task)"]
    ETL["ETL & Load<br/>etl.py -> load_to_duckdb.py"]
    WH["Warehouse Table<br/>fact_task"]
    VIEW["Metric View<br/>m22_task_completion_rate"]
    OUT["API & Dashboard<br/>GET /metrics/M22 & app.py"]
    RAW --> ETL --> WH --> VIEW --> OUT
```