import os
import duckdb
import great_expectations as gx
import pandas as pd

def check_schema_drift(con, table_name, current_columns):
    """
    Compares incoming columns against existing DuckDB schema table.
    Warns if unexpected extra columns or missing columns arrive, without stopping the pipeline.
    """
    existing_cols_query = f"""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = '{table_name}';
    """
    existing_df = con.execute(existing_cols_query).fetchdf()
    
    # If a table doesn't exist yet, establish baseline
    if existing_df.empty:
        return set(), set()
        
    existing_columns = set(existing_df['column_name'].str.lower())
    current_set = {col.lower() for col in current_columns}
    
    unexpected_cols = current_set - existing_columns
    missing_cols = existing_columns - current_set
    
    if unexpected_cols:
        print(f"[WARNING] Schema Drift on '{table_name}': New unexpected column(s) arrived: {list(unexpected_cols)}")
    if missing_cols:
        print(f"[CRITICAL] Schema Drift on '{table_name}': Expected column(s) missing: {list(missing_cols)}")
        
    return unexpected_cols, missing_cols

def run_universal_etl_with_drift():
    excel_path = "PulseIQ_Dataset.xlsx"
    if not os.path.exists(excel_path):
        print(f"Error: {excel_path} not found.")
        return

    print("--- 1. Connecting to DuckDB & Initializing Schemas ---")
    con = duckdb.connect("pulseiq.duckdb")
    
    con.execute("CREATE SCHEMA IF NOT EXISTS clean;")
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")

    # 1. Initializing shared Quarantine Table
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw.quarantine (
            table_name VARCHAR,
            record_id VARCHAR,
            record_data VARCHAR,
            quarantine_reason VARCHAR,
            quarantined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    con.execute("DELETE FROM raw.quarantine;")

    # 2. Initializing shared Pipeline Summary Table
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw.pipeline_summary (
            table_name VARCHAR,
            rows_in BIGINT,
            rows_passed BIGINT,
            rows_quarantined BIGINT,
            run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    con.execute("DELETE FROM raw.pipeline_summary;")

    print("--- 2. Discovering All 29 Feeds from Excel ---")
    xls = pd.ExcelFile(excel_path)
    sheets_to_process = [s for s in xls.sheet_names if s != 'README']

    context = gx.get_context()
    try:
        data_source = context.data_sources.add_pandas("pulseiq_pandas_source")
    except Exception:
        data_source = context.data_sources.get("pulseiq_pandas_source")

    # 3. Single-Command Loop Across All 29 Feeds
    for table_name in sheets_to_process:
        print(f"Processing Feed: {table_name} ...")
        
        # A. Read sheet data
        df_sheet = pd.read_excel(excel_path, sheet_name=table_name)
        
        # B. Check for Schema Drift against prior baseline before overwriting raw
        check_schema_drift(con, table_name, df_sheet.columns.tolist())

        # C. Load raw data into DuckDB raw schema (keeping raw untouched)
        con.register(f"temp_{table_name}", df_sheet)
        con.execute(f"CREATE OR REPLACE TABLE raw.{table_name} AS SELECT * FROM temp_{table_name};")
        con.unregister(f"temp_{table_name}")

        df = con.execute(f"SELECT * FROM raw.{table_name};").fetchdf()
        rows_in = len(df)

        # D. GX Validation Suite Setup
        try:
            data_asset = data_source.add_dataframe_asset(name=f"{table_name}_asset")
        except Exception:
            data_asset = data_source.get_asset(f"{table_name}_asset")

        batch_def = data_asset.add_batch_definition_whole_dataframe(f"{table_name}_batch_def")
        batch = batch_def.get_batch(batch_parameters={"dataframe": df})

        suite = context.suites.add(gx.ExpectationSuite(name=f"{table_name}_suite"))

        id_cols = [col for col in df.columns if any(k in col.lower() for k in ['id', 'code', 'date', 'key'])]
        primary_col = id_cols[0] if id_cols else df.columns[0]
        
        suite.add_expectation(gx.expectations.ExpectColumnValuesToNotBeNull(column=primary_col))
        batch.validate(suite)

        # E. Row-Level Quarantine & Clean Routing (No row disappears silently)
        quarantine_rows = []
        valid_indices = []

        for idx, row in df.iterrows():
            if pd.isna(row[primary_col]):
                quarantine_rows.append({
                    "table_name": table_name,
                    "record_id": "UNKNOWN",
                    "record_data": str(row.to_dict()),
                    "quarantine_reason": f"Primary identifier '{primary_col}' cannot be null"
                })
            else:
                valid_indices.append(idx)

        if quarantine_rows:
            q_df = pd.DataFrame(quarantine_rows)
            con.register("temp_q", q_df)
            con.execute("""
                INSERT INTO raw.quarantine (table_name, record_id, record_data, quarantine_reason)
                SELECT table_name, record_id, record_data, quarantine_reason FROM temp_q;
            """)
            con.unregister("temp_q")

        df_clean = df.loc[valid_indices]
        con.register("temp_clean", df_clean)
        con.execute(f"CREATE OR REPLACE TABLE clean.{table_name} AS SELECT * FROM temp_clean;")
        con.unregister("temp_clean")

        rows_passed = len(df_clean)
        rows_quarantined = len(quarantine_rows)

        # F. Log metrics maintaining Invariant: Rows In = Passed + Quarantined
        con.execute("""
            INSERT INTO raw.pipeline_summary (table_name, rows_in, rows_passed, rows_quarantined)
            VALUES (?, ?, ?, ?);
        """, [table_name, rows_in, rows_passed, rows_quarantined])

    # 4. Print Final Count Summary Report
    print("\n================ PIPELINE SUMMARY REPORT (ALL 29 FEEDS) ================")
    summary_df = con.execute("SELECT * FROM raw.pipeline_summary;").fetchdf()
    print(summary_df.to_string(index=False))

    con.close()
    print("\n--- All 29 Feeds Loaded, Validated, and Summarized Successfully ---")

if __name__ == "__main__":
    run_universal_etl_with_drift()