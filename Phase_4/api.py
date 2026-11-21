from datetime import datetime, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "pulseiq.duckdb"

app = FastAPI(
    title="PulseIQ Governed Metrics API",
    description="Exposes governed PulseIQ metrics (M01, M04, M09, M16, M22) with definitions, sources, freshness, and end-to-end lineage.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

EXPOSED_METRICS: dict[str, dict[str, Any]] = {
    "M01": {
        "metric_id": "M01",
        "fallback_name": "Headcount",
        "fallback_definition": "Total active headcount across departments for the latest reporting month.",
        "unit": "employees",
        "view_name": "m01_headcount",
        "raw_source": "PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly",
        "warehouse_table": "fact_headcount_monthly, dim_employee",
        "etl_step": "etl.py (cleaning & SCD/status normalization) -> load_to_duckdb.py",
        "dashboard_location": "Executive / Workforce views & Self-Service KPI Explorer",
        "query": """
            SELECT CAST(MAX(month_start_date) AS VARCHAR) AS latest_period,
                   SUM(headcount) AS metric_value
            FROM m01_headcount
            WHERE month_start_date = (SELECT MAX(month_start_date) FROM m01_headcount)
        """,
    },
    "M04": {
        "metric_id": "M04",
        "fallback_name": "Monthly Attrition Rate",
        "fallback_definition": "Monthly employee attrition rate expressed as a percentage.",
        "unit": "%",
        "view_name": "m04_attrition_rate_monthly",
        "raw_source": "PulseIQ_Dataset.xlsx -> dim_employee / fact_headcount_monthly",
        "warehouse_table": "fact_headcount_monthly, dim_employee",
        "etl_step": "etl.py -> load_to_duckdb.py",
        "dashboard_location": "Attrition / Workforce views & Self-Service KPI Explorer",
        "query": """
            SELECT CAST(MAX(month_start_date) AS VARCHAR) AS latest_period,
                   ROUND(AVG(attrition_rate_monthly), 2) AS metric_value
            FROM m04_attrition_rate_monthly
            WHERE month_start_date = (SELECT MAX(month_start_date) FROM m04_attrition_rate_monthly)
        """,
    },
    "M09": {
        "metric_id": "M09",
        "fallback_name": "Employer Payroll Cost",
        "fallback_definition": "Total employer payroll cost including gross pay, statutory/benefits contributions, and employer taxes.",
        "unit": "INR",
        "view_name": "m09_payroll_cost",
        "raw_source": "PulseIQ_Dataset.xlsx -> fact_payroll",
        "warehouse_table": "fact_payroll",
        "etl_step": "etl.py -> load_to_duckdb.py",
        "dashboard_location": "Payroll / Cost views & Self-Service KPI Explorer",
        "query": """
            SELECT 'latest' AS latest_period,
                   ROUND(SUM(employer_cost), 2) AS metric_value
            FROM m09_payroll_cost
        """,
    },
    "M16": {
        "metric_id": "M16",
        "fallback_name": "Revenue",
        "fallback_definition": "Recognized revenue from general ledger revenue accounts (4001–4004) in the latest period.",
        "unit": "INR",
        "view_name": "m16_revenue",
        "raw_source": "PulseIQ_Dataset.xlsx -> fact_ledger, dim_account",
        "warehouse_table": "fact_ledger, dim_account",
        "etl_step": "etl.py -> load_to_duckdb.py",
        "dashboard_location": "Finance / Executive views & Self-Service KPI Explorer",
        "query": """
            SELECT SUBSTR(CAST(date_key AS VARCHAR), 1, 6) AS latest_period,
                   ROUND(-SUM(signed_amount_debit_positive), 2) AS metric_value
            FROM fact_ledger
            WHERE CAST(account_code AS INTEGER) BETWEEN 4001 AND 4004
              AND SUBSTR(CAST(date_key AS VARCHAR), 1, 6) = (
                  SELECT MAX(SUBSTR(CAST(date_key AS VARCHAR), 1, 6))
                  FROM fact_ledger
                  WHERE CAST(account_code AS INTEGER) BETWEEN 4001 AND 4004
              )
            GROUP BY 1
        """,
    },
    "M22": {
        "metric_id": "M22",
        "fallback_name": "Task Completion Rate",
        "fallback_definition": "Percentage of tasks completed out of total tasks per team and sprint.",
        "unit": "%",
        "view_name": "m22_task_completion_rate",
        "raw_source": "PulseIQ_Dataset.xlsx -> fact_task",
        "warehouse_table": "fact_task",
        "etl_step": "etl.py -> load_to_duckdb.py",
        "dashboard_location": "Operations / Team Productivity & Self-Service KPI Explorer",
        "query": """
            SELECT CAST(MAX(sprint_id) AS VARCHAR) AS latest_period,
                   ROUND(AVG(completion_rate), 2) AS metric_value
            FROM m22_task_completion_rate
        """,
    },
}


def _get_connection() -> duckdb.DuckDBPyConnection:
    if not DB_PATH.exists():
        raise HTTPException(status_code=503, detail=f"Warehouse database not found at {DB_PATH}")
    return duckdb.connect(str(DB_PATH), read_only=True)


def _freshness_info() -> dict[str, Any]:
    ref_dt_utc = (
        datetime.fromtimestamp(DB_PATH.stat().st_mtime, tz=timezone.utc)
        if DB_PATH.exists()
        else datetime.now(timezone.utc)
    )
    ref_ts_utc = ref_dt_utc.isoformat()
    ref_ts_ist = ref_dt_utc.astimezone(IST).isoformat()
    return {
        "last_refreshed_at_utc": ref_ts_utc,
        "last_refreshed_at_ist": ref_ts_ist,
        "freshness_statement": (
            f"Warehouse snapshot last updated at {ref_ts_utc} ({ref_ts_ist}) "
            "(sourced from pulseiq.duckdb; metrics reflect the latest loaded period "
            "in each underlying view/table)."
        ),
    }


def _load_catalog_row(con: duckdb.DuckDBPyConnection, metric_id: str) -> dict[str, str]:
    tables = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    for tbl in ("metric_dictionary", "metric_catalog"):
        if tbl in tables:
            df = con.execute(
                f"SELECT * FROM {tbl} WHERE UPPER(TRIM(CAST(metric_id AS VARCHAR))) = ?",
                [metric_id],
            ).fetchdf()
            if not df.empty:
                row = df.iloc[0].to_dict()
                name = str(row.get("metric_name") or "").strip()
                defn = str(row.get("business_definition") or row.get("definition") or "").strip()
                src = str(row.get("source_table") or row.get("source") or "").strip()
                return {"name": name, "definition": defn, "source": src}
    return {"name": "", "definition": "", "source": ""}


def _build_lineage(cfg: dict[str, Any]) -> dict[str, Any]:
    mid = cfg["metric_id"]
    mermaid = "\n".join([
        "flowchart LR",
        f'    RAW["Raw Source<br/>{cfg["raw_source"]}"]',
        f'    ETL["ETL & Load<br/>{cfg["etl_step"]}"]',
        f'    WH["Warehouse Table<br/>{cfg["warehouse_table"]}"]',
        f'    VIEW["Metric View<br/>{cfg["view_name"]}"]',
        f'    API["FastAPI Endpoint<br/>GET /metrics/{mid}"]',
        f'    APP["Dashboard<br/>{cfg["dashboard_location"]}"]',
        "    RAW --> ETL --> WH --> VIEW --> API",
        "    VIEW --> APP",
    ])
    return {
        "metric_id": mid,
        "steps": [
            {"stage": "raw_table", "label": cfg["raw_source"]},
            {"stage": "etl", "label": cfg["etl_step"]},
            {"stage": "warehouse_table", "label": cfg["warehouse_table"]},
            {"stage": "metric_view", "label": cfg["view_name"]},
            {"stage": "api_and_dashboard", "label": f"GET /metrics/{mid} & {cfg['dashboard_location']}"},
        ],
        "mermaid": mermaid,
    }


def _evaluate_metric(metric_id: str) -> dict[str, Any]:
    mid = metric_id.strip().upper()
    if mid not in EXPOSED_METRICS:
        raise HTTPException(
            status_code=404,
            detail=f"Metric '{metric_id}' is not exposed by this API. Supported metrics: {sorted(EXPOSED_METRICS.keys())}",
        )

    cfg = EXPOSED_METRICS[mid]
    freshness = _freshness_info()

    with _get_connection() as con:
        cat = _load_catalog_row(con, mid)
        try:
            res_df: pd.DataFrame = con.execute(cfg["query"]).fetchdf()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Failed to query {mid}: {exc}") from exc

    latest_period = None
    value: Any = None
    if not res_df.empty:
        row = res_df.iloc[0]
        latest_period = None if pd.isna(row.get("latest_period")) else str(row.get("latest_period"))
        raw_val = row.get("metric_value")
        if pd.notna(raw_val):
            value = float(raw_val) if isinstance(raw_val, (float, int)) or "." in str(raw_val) else int(raw_val)

    metric_name = cat["name"] or cfg["fallback_name"]
    definition = cat["definition"] or cfg["fallback_definition"]
    source_label = f"{cfg['view_name']} ({cat['source'] or cfg['warehouse_table']})"

    return {
        "metric_id": mid,
        "metric_name": metric_name,
        "value": value,
        "unit": cfg["unit"],
        "latest_period": latest_period,
        "definition": definition,
        "source": source_label,
        "last_refresh": freshness["last_refreshed_at_utc"],
        "freshness_statement": freshness["freshness_statement"],
        "lineage": _build_lineage(cfg),
    }


@app.get("/health")
def health() -> dict[str, Any]:
    freshness = _freshness_info()
    return {
        "status": "ok",
        "exposed_metrics": list(EXPOSED_METRICS.keys()),
        **freshness,
    }


@app.get("/metrics")
def list_metrics() -> dict[str, Any]:
    freshness = _freshness_info()
    items = [_evaluate_metric(mid) for mid in EXPOSED_METRICS]
    return {
        "count": len(items),
        **freshness,
        "metrics": items,
    }


@app.get("/metrics/{metric_id}")
def get_metric(metric_id: str) -> dict[str, Any]:
    return _evaluate_metric(metric_id)


@app.get("/lineage")
def get_all_lineage() -> dict[str, Any]:
    freshness = _freshness_info()
    return {
        "count": len(EXPOSED_METRICS),
        **freshness,
        "lineage": [_build_lineage(cfg) for cfg in EXPOSED_METRICS.values()],
    }


@app.get("/lineage/{metric_id}")
def get_metric_lineage(metric_id: str) -> dict[str, Any]:
    mid = metric_id.strip().upper()
    if mid not in EXPOSED_METRICS:
        raise HTTPException(
            status_code=404,
            detail=f"Metric '{metric_id}' is not exposed by this API. Supported metrics: {sorted(EXPOSED_METRICS.keys())}",
        )
    freshness = _freshness_info()
    return {
        **freshness,
        **_build_lineage(EXPOSED_METRICS[mid]),
    }