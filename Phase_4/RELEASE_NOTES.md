## Release Notes — PulseIQ v1.0.0

**Release Date: November 22, 2026**

**Version: v1.0.0** (Final Handover)

PulseIQ v1.0.0 is thr first complete, tested release. It brings together people, payroll, finance, and team delivery numbers into one trustworthy place so leaders can make decisions with confidence.

## What Is Included

One Reconciled Data Warehouse (pulseiq.duckdb): Combines HR, payroll, accounting, invoice, and task tables from PulseIQ_Dataset.xlsx. Payroll and accounting match across all 18 months (Apr 2025 – Sep 2026), and open customer invoices tie out to ₹13.94 Cr (62 open invoices).

Interactive Dashboard (app.py): A 12-page Streamlit web app where teams can explore headcount, exits, payroll vs. budget, profit & loss, overdue invoices, team task blockers, flagged payroll anomalies, and role-aware KPIs (M01–M28).

Governed Metrics API (api.py): A FastAPI service (/health, /metrics, /lineage) that serves verified headline metrics (M01, M04, M09, M16, M22) with data freshness timestamps and clear lineage.

Monthly Report Generator & Handover Docs: Includes build_report.py to generate monthly Excel report packs with one command, Lineage.md data flow diagrams, API-example-responses.md, README.md, and the 9-slide board deck (PulseIQ_Board_Pack_v1.0.0.pptx).

## What Is Not Included

**Live Two-Way Sync Back to HR or Accounting Tools:** PulseIQ reads from our reporting snapshots, here updating filters or exports do not change live records.

**Individual Salary Dumps or Personal Employee Details:** Reports and self-service views focus on team and department trends rather than exposing private employee data.

**An Immediate 2027 Hiring Freeze or Headcount Cut Recommendation:** We intentionally left this out of our board recommendations because long-range forecasts widen further into 2027, and future hiring depends on upcoming sales deals not yet reflected in historical headcount data.

## Known Limits & Things to Keep in Mind

**Four Excluded Payroll Dates & Two Unmapped Rows:** Four period-end dates (2025-05-31, 2025-12-31, 2026-02-28, and 2026-04-30, totaling 1,620 rows) are filtered out in payroll views, and 2 payroll rows have an unassigned employee key (-1). Even so, all 18 months reconcile against the ledger.

**Small-Group Privacy Rules:** Any team or slice with fewer than 5 people (or 10 for attrition views) is automatically hidden in self-service views to protect privacy and avoid misleading percentages.

**Data Quality Check Alignment:** When running the 14 data quality rules (DQ-C01 to DQ-C14), always double-check that column names match the active database schema so SQL errors are not ignored.

**Free-Tier Hosting Wake-Up Time:** If the hosted web app or API sits idle, the first request may take 30–60 seconds to wake up.
