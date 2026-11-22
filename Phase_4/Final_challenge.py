from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "PulseIQ_Dataset.xlsx"
RECON_PATH = BASE_DIR / "unlock_PQ-09_reconciliation_answer_key.csv"


def run_triage():
    print("=== 1. PAYROLL VS. LEDGER RECONCILIATION CHECK ===")
    recon = pd.read_csv(RECON_PATH)
    max_diff = recon["payroll_vs_ledger_difference"].abs().max()
    latest = recon.iloc[-1]
    print(f"Months checked: {len(recon)} ({recon['month'].iloc[0]} to {latest['month']})")
    print(f"Max absolute payroll-vs-ledger difference: {max_diff}")
    print(
        f"Latest month ({latest['month']}): "
        f"Employer Cost = {latest['payroll_employer_cost']:,.2f}, "
        f"Ledger Revenue = {latest['ledger_revenue']:,.2f}, "
        f"Open Receivables = {latest['receivables_closing_balance']:,.2f}"
    )

    print("\n=== 2. TOP ANOMALIES BY MONEY AT RISK ===")
    anom = pd.read_excel(EXCEL_PATH, sheet_name="fact_anomaly")
    by_reason = (
        anom.groupby("reason_code", dropna=False)
        .agg(flags=("result_id", "count"), total_money_at_risk=("money_at_risk", "sum"))
        .sort_values("total_money_at_risk", ascending=False)
    )
    print(by_reason.head(6).to_string())

    print("\n=== 3. TOP 5 HIGHEST-RISK INDIVIDUAL RECORDS ===")
    cols = [c for c in ["result_id", "reason_code", "money_at_risk", "severity", "status"] if c in anom.columns]
    top_rows = anom.sort_values("money_at_risk", ascending=False)[cols].head(5)
    print(top_rows.to_string(index=False))


if __name__ == "__main__":
    run_triage()