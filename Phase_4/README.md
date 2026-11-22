# PulseIQ · Workforce & Financial Analytics Platform

PulseIQ is an executive workforce, payroll, and financial analytics platform backed by a governed DuckDB warehouse, automated data quality gatekeepers, a multi-page Streamlit dashboard, and a one-command monthly Excel report pack generator.

---

## Project Structure
```text
Phase 4
├── .github/workflows/
│   └── monthly_report.yml     # Automated monthly report generation (GitHub Actions)
├── PulseIQ_Dataset.xlsx       # Master raw source workbook (29 data & metadata sheets)
├── warehouse.py               # Builds pulseiq.duckdb, enforces PKs, DQ checks & 28 metric views
├── etl.py                     # Ingestion & Great Expectations data quality validation pipeline
├── load_to_duckdb.py          # Standalone raw Excel-to-DuckDB loader
├── build_report.py            # CLI generator for monthly executive Excel report packs
├── app.py                     # Multi-page Streamlit executive analytics dashboard
├── requirements.txt           # Pinned Python package versions
├── 
└── README.md                  # Setup, execution, and release documentation
```
---

## Setup Instructions (Clean Machine)

### 1. Prerequisites
* **Python 3.14** installed on your system
* **Git** (if cloning from a repository)

### 2. Clone or Open the Project Folder
```bash
git clone https://github.com/<your-username>/pulseiq.git
cd pulseiq
```

### 3. Create & Activate a Virtual Environment
go to ypur project path in cmd and then

* **Windows (PowerShell / Command Prompt):**
  ```bash
  python -m venv venv
  venv\Scripts\activate
  ```
* **macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 4. Install Pinned Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Running the Platform

### Step 1: Build the DuckDB Warehouse & Governed Views
Run the ETL(extract, trasnfor, load) pipeline and warehouse to ingest `PulseIQ_Dataset.xlsx`, enforce primary keys, execute data quality checks, and materialize all 28 governed semantic metric views into `pulseiq.duckdb`:

```bash
python load_to_duckdb.py
python etl.py
python warehouse.py
```

### Step 2: Launch the Interactive Dashboard
Start the Streamlit web application:
```bash
streamlit run app.py
```
The dashboard will open automatically in your default browser at `http://localhost:8501`.

### Step 3: Live Links for all services (app.py & api.py)

* **Live Dashboard(Deployed on Streamlit Community Cloud):** [PulseIQ Streamlit App](https://pulseiq-growmar-data-analyst-gm00093.streamlit.app/)

* **Use this to wake the API live server up:**
```Powershell
curl.exe -s https://metrics-api-and-data-lineage-gm00093.onrender.com/health | python -m json.tool
```
* **API Service URL:** [API Service URL Link](https://metrics-api-and-data-lineage-gm00093.onrender.com)

* **Interactive Docs (Swagger UI):** [Swagger UI for docs to check API response](https://metrics-api-and-data-lineage-gm00093.onrender.com/docs)

### Step 4: Generate a Monthly Report Pack (One Command)
Generate an executive Excel report pack (`PulseIQ_Monthly_Report_YYYY-MM.xlsx`) stamped with the reporting period, official data cut-off date, and generation timestamp:
```bash
python build_report.py --month 2026-09
```
*(Replace `2026-09` with any valid `YYYY-MM` period in the dataset.)*

---

## Automated Scheduling (GitHub Actions)
The workflow in `.github/workflows/monthly_report.yml` automatically builds the monthly report pack at **00:30 UTC on the 1st of every month** (`30 0 1 * *`) and uploads the generated `.xlsx` file. It can also be manually triggered by following **Actions > Monthly Executive Report Generator > Run workflow**.