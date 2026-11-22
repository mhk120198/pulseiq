# Metrics API and data lineage (`api.py`)

**Base URL (local development):** `http://127.0.0.1:8000`

### Running the API Server

Ruun this From `Phase_4` with your virtual environment active:

```powershell
uvicorn api:app --reload --port 8000
```

---

## Supported Governed Metrics

| Metric ID | Metric Name | Unit | Primary Warehouse / View Source |
| :--- | :--- | :--- | :--- |
| `M01` | Headcount | `employees` | `m01_headcount` (`fact_headcount_monthly`, `dim_employee`) |
| `M04` | Attrition rate (monthly) | `%` | `m04_attrition_rate_monthly` (`fact_headcount_monthly`, `dim_employee`) |
| `M09` | Payroll cost (employer cost) | `INR` | `m09_payroll_cost` (`fact_payroll`) |
| `M16` | Revenue | `INR` | `m16_revenue` (`fact_ledger`, `dim_account`) |
| `M22` | Task completion rate | `%` | `m22_task_completion_rate` (`fact_task`) |

---

## Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health status, supported metric IDs, and snapshot freshness timestamps (UTC & IST). |
| `GET` | `/metrics` | Returns all 5 governed metrics with current values, units, latest periods, definitions, sources, freshness details, and lineage. |
| `GET` | `/metrics/{metric_id}` | Returns for a single governed metric (`M01`, `M04`, `M09`, `M16`, `M22`). Returns `404` if unsupported. |
| `GET` | `/lineage` | Returns lineage steps and Mermaid flowchart strings for all defined metrics. |
| `GET` | `/lineage/{metric_id}` | Returns lineage and Mermaid flowchart string for a single metric (`404` if unsupported). |

---

## Working Examples (PowerShell)

### 1. Health & Freshness Check

```powershell
curl.exe -s http://127.0.0.1:8000/health | python -m json.tool
```
Example response:

```json
{  
    "status": "ok",
    "exposed_metrics": [
        "M01",
        "M04",
        "M09",
        "M16",
        "M22"
    ],
    "last_refreshed_at_utc": "2026-11-17T14:48:02.882333+00:00",
    "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table)."
}
```
### 2. List All 5 Governed Metrics

```powershell
curl.exe -s http://127.0.0.1:8000/metrics | python -m json.tool
```
Example response:

```json
{
    "count": 5,
    "last_refreshed_at_utc": "2026-11-17T14:48:02.882333+00:00",
    "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
    "metrics": [
        {
            "metric_id": "M01",
            "metric_name": "Headcount",
            "value": 441.0,
            "unit": "employees",
            "latest_period": "2026-09-01 00:00:00",
            "definition": "Active employees on the last day of the month (permanent and contract).",
            "source": "m01_headcount (fact_headcount_monthly / dim_employee)",
            "last_refresh": "2026-11-17T14:48:02.882333+00:00",
            "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
            "lineage": {
                "metric_id": "M01",
                "steps": [
                    {
                        "stage": "raw_table",
                        "label": "PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly"
                    },
                    {
                        "stage": "etl",
                        "label": "etl.py (cleaning & SCD/status normalization) -> load_to_duckdb.py"
                    },
                    {
                        "stage": "warehouse_table",
                        "label": "fact_headcount_monthly, dim_employee"
                    },
                    {
                        "stage": "metric_view",
                        "label": "m01_headcount"
                    },
                    {
                        "stage": "api_and_dashboard",
                        "label": "GET /metrics/M01 & Executive / Workforce views & Self-Service KPI Explorer"
                    }
                ],
                "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly\"]\n    ETL[\"ETL & Load<br/>etl.py (cleaning & SCD/status normalization) -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_headcount_monthly, dim_employee\"]\n    VIEW[\"Metric View<br/>m01_headcount\"]\n    API[\"FastAPI Endpoint<br/>GET /metrics/M01\"]\n    APP[\"Dashboard<br/>Executive / Workforce views & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
            }
        },
        {
            "metric_id": "M04",
            "metric_name": "Attrition rate (monthly)",
            "value": 0.34,
            "unit": "%",
            "latest_period": "2026-09-01 00:00:00",
            "definition": "Share of people who left in the month.",
            "source": "m04_attrition_rate_monthly (fact_headcount_monthly)",
            "last_refresh": "2026-11-17T14:48:02.882333+00:00",
            "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
            "lineage": {
                "metric_id": "M04",
                "steps": [
                    {
                        "stage": "raw_table",
                        "label": "PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly"
                    },
                    {
                        "stage": "etl",
                        "label": "etl.py -> load_to_duckdb.py"
                    },
                    {
                        "stage": "warehouse_table",
                        "label": "fact_headcount_monthly, dim_employee"
                    },
                    {
                        "stage": "metric_view",
                        "label": "m04_attrition_rate_monthly"
                    },
                    {
                        "stage": "api_and_dashboard",
                        "label": "GET /metrics/M04 & Attrition / Workforce views & Self-Service KPI Explorer"
                    }
                ],
                "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly\"]\n    ETL[\"ETL & Load<br/>etl.py -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_headcount_monthly, dim_employee\"]\n    VIEW[\"Metric View<br/>m04_attrition_rate_monthly\"]\n    API[\"FastAPIEndpoint<br/>GET /metrics/M04\"]\n    APP[\"Dashboard<br/>Attrition / Workforce views & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
            }
        },
        {
            "metric_id": "M09",
            "metric_name": "Payroll cost (employer cost)",
            "value": 852997031.05,
            "unit": "INR",
            "latest_period": "latest",
            "definition": "Full cost of employees to the company: gross pay plus employer PF and ESI.",
            "source": "m09_payroll_cost (fact_payroll)",
            "last_refresh": "2026-11-17T14:48:02.882333+00:00",
            "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
            "lineage": {
                "metric_id": "M09",
                "steps": [
                    {
                        "stage": "raw_table",
                        "label": "PulseIQ_Dataset.xlsx -> fact_payroll"
                    },
                    {
                        "stage": "etl",
                        "label": "etl.py -> load_to_duckdb.py"
                    },
                    {
                        "stage": "warehouse_table",
                        "label": "fact_payroll"
                    },
                    {
                        "stage": "metric_view",
                        "label": "m09_payroll_cost"
                    },
                    {
                        "stage": "api_and_dashboard",
                        "label": "GET /metrics/M09 & Payroll / Cost views & Self-Service KPI Explorer"
                    }
                ],
                "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> fact_payroll\"]\n    ETL[\"ETL & Load<br/>etl.py -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_payroll\"]\n    VIEW[\"Metric View<br/>m09_payroll_cost\"]\n    API[\"FastAPI Endpoint<br/>GET /metrics/M09\"]\n    APP[\"Dashboard<br/>Payroll / Cost views & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
            }
        },
        {
            "metric_id": "M16",
            "metric_name": "Revenue",
            "value": 80268200.0,
            "unit": "INR",
            "latest_period": "202609",
            "definition": "Income booked in the ledger (accounts 4001-4004).",
            "source": "m16_revenue (fact_ledger)",
            "last_refresh": "2026-11-17T14:48:02.882333+00:00",
            "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
            "lineage": {
                "metric_id": "M16",
                "steps": [
                    {
                        "stage": "raw_table",
                        "label": "PulseIQ_Dataset.xlsx -> fact_ledger, dim_account"
                    },
                    {
                        "stage": "etl",
                        "label": "etl.py -> load_to_duckdb.py"
                    },
                    {
                        "stage": "warehouse_table",
                        "label": "fact_ledger, dim_account"
                    },
                    {
                        "stage": "metric_view",
                        "label": "m16_revenue"
                    },
                    {
                        "stage": "api_and_dashboard",
                        "label": "GET /metrics/M16 & Finance / Executive views & Self-Service KPI Explorer"
                    }
                ],
                "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> fact_ledger, dim_account\"]\n    ETL[\"ETL & Load<br/>etl.py -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_ledger, dim_account\"]\n    VIEW[\"Metric View<br/>m16_revenue\"]\n    API[\"FastAPI Endpoint<br/>GET /metrics/M16\"]\n    APP[\"Dashboard<br/>Finance / Executive views & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
            }
        },
        {
            "metric_id": "M22",
            "metric_name": "Task completion rate",
            "value": 87.06,
            "unit": "%",
            "latest_period": "SP-38",
            "definition": "Tasks done divided by tasks planned in the sprint (cancelled tasks excluded).",
            "source": "m22_task_completion_rate (fact_task)",
            "last_refresh": "2026-11-17T14:48:02.882333+00:00",
            "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
            "lineage": {
                "metric_id": "M22",
                "steps": [
                    {
                        "stage": "raw_table",
                        "label": "PulseIQ_Dataset.xlsx -> fact_task"
                    },
                    {
                        "stage": "etl",
                        "label": "etl.py -> load_to_duckdb.py"
                    },
                    {
                        "stage": "warehouse_table",
                        "label": "fact_task"
                    },
                    {
                        "stage": "metric_view",
                        "label": "m22_task_completion_rate"
                    },
                    {
                        "stage": "api_and_dashboard",
                        "label": "GET /metrics/M22 & Operations / Team Productivity & Self-Service KPI Explorer"
                    }
                ],
                "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> fact_task\"]\n    ETL[\"ETL & Load<br/>etl.py -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_task\"]\n    VIEW[\"Metric View<br/>m22_task_completion_rate\"]\n    API[\"FastAPI Endpoint<br/>GET /metrics/M22\"]\n    APP[\"Dashboard<br/>Operations / Team Productivity & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
            }
        }
    ]
}
```

### 3. Get a Single Metric (`M16` — Revenue)

```powershell
curl.exe -s http://127.0.0.1:8000/metrics/M16 | python -m json.tool
```

Example response:

```json
{
"metric_id": "M16",
    "metric_name": "Revenue",
    "value": 80268200.0,
    "unit": "INR",
    "latest_period": "202609",
    "definition": "Income booked in the ledger (accounts 4001-4004).",
    "source": "m16_revenue (fact_ledger)",
    "last_refresh": "2026-11-17T14:48:02.882333+00:00",
    "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
    "lineage": {
        "metric_id": "M16",
        "steps": [
            {
                "stage": "raw_table",
                "label": "PulseIQ_Dataset.xlsx -> fact_ledger, dim_account"
            },
            {
                "stage": "etl",
                "label": "etl.py -> load_to_duckdb.py"
            },
            {
                "stage": "warehouse_table",
                "label": "fact_ledger, dim_account"
            },
            {
                "stage": "metric_view",
                "label": "m16_revenue"
            },
            {
                "stage": "api_and_dashboard",
                "label": "GET /metrics/M16 & Finance / Executive views & Self-Service KPI Explorer"
            }
        ],
        "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> fact_ledger, dim_account\"]\n    ETL[\"ETL & Load<br/>etl.py -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_ledger, dim_account\"]\n    VIEW[\"Metric View<br/>m16_revenue\"]\n    API[\"FastAPI Endpoint<br/>GET /metrics/M16\"]\n    APP[\"Dashboard<br/>Finance / Executive views & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
    }
}
```

### 4. Get Lineage for a Single Metric (`M01` — Headcount)

```powershell
curl.exe -s http://127.0.0.1:8000/lineage/M01 | python -m json.tool
```
Example response:

```json
{
    "last_refreshed_at_utc": "2026-11-17T14:48:02.882333+00:00",
    "freshness_statement": "Warehouse snapshot last updated at 2026-11-17T14:48:02.882333+00:00 (sourced from pulseiq.duckdb; metrics reflect the latest loaded period in each underlying view/table).",
    "metric_id": "M01",
    "steps": [
        {
            "stage": "raw_table",
            "label": "PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly"
        },
        {
            "stage": "etl",
            "label": "etl.py (cleaning & SCD/status normalization) -> load_to_duckdb.py"
        },
        {
            "stage": "warehouse_table",
            "label": "fact_headcount_monthly, dim_employee"
        },
        {
            "stage": "metric_view",
            "label": "m01_headcount"
        },
        {
            "stage": "api_and_dashboard",
            "label": "GET /metrics/M01 & Executive / Workforce views & Self-Service KPI Explorer"
        }
    ],
    "mermaid": "flowchart LR\n    RAW[\"Raw Source<br/>PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly\"]\n    ETL[\"ETL & Load<br/>etl.py (cleaning & SCD/status normalization) -> load_to_duckdb.py\"]\n    WH[\"Warehouse Table<br/>fact_headcount_monthly, dim_employee\"]\n    VIEW[\"Metric View<br/>m01_headcount\"]\n    API[\"FastAPI Endpoint<br/>GET /metrics/M01\"]\n    APP[\"Dashboard<br/>Executive / Workforce views & Self-Service KPI Explorer\"]\n    RAW --> ETL --> WH --> VIEW --> API\n    VIEW --> APP"
}
```

### 5. Test `404` Handling on an Unsupported Metric (`M99`)

```powershell
curl.exe -i -s http://127.0.0.1:8000/metrics/M99
```

Expected status and payload:

```http
HTTP/1.1 404 Not Found
date: Sat, 21 Nov 2026 14:43:25 GMT
server: uvicorn
content-length: 108
content-type: application/json
vary: Origin
```

```json
{"detail":"Metric 'M99' is not exposed by this API. Supported metrics: ['M01', 'M04', 'M09', 'M16', 'M22']"}
```

---

## Data Freshness & Lineage Reference

* **Warehouse file:** `pulseiq.duckdb`
* **Freshness note:** Timestamps reflect the warehouse snapshot modification/refresh time; individual metric values reflect the latest load period in their respective view or table.
* **Full visual lineage diagrams:** See [Lineage.md](./Lineage.md).

## Live Deployment (Render)

* **Use this to wake the API live server up:**
```Powershell
curl.exe -s https://metrics-api-and-data-lineage-gm00093.onrender.com/health | python -m json.tool
```
* **API Service URL:** [Link](https://metrics-api-and-data-lineage-gm00093.onrender.com)
* **Interactive Docs (Swagger UI):** [Link](https://metrics-api-and-data-lineage-gm00093.onrender.com/docs)
* **Repository & Architecture:** Deployed from the same GitHub repository (`Phase_4`) with a separate Render Web Service (`uvicorn api:app --host 0.0.0.0 --port $PORT`), while the Streamlit dashboard (`app.py`) runs on Streamlit cloud service [PulseIQ Streamlit App](https://pulseiq-growmar-data-analyst-gm00093.streamlit.app/).
* **Free-Tier Note:** On Render's free instance tier, requests after idle periods may experience a cold start delay while the service wakes up.