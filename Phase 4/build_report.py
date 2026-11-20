import argparse
import pandas as pd
import os

def generate_monthly_report(target_month="2026-09"):
    excel_path = "PulseIQ_Dataset.xlsx"
    if not os.path.exists(excel_path):
        print(f"Error: {excel_path} not found.")
        return
    
    print(f"=== Generating PulseIQ Monthly Report Pack for {target_month} ===")
    print(f"Data Cut-off Date: {target_month}-30")
    print("-" * 65)
    
    xls = pd.ExcelFile(excel_path)
    
    # Read sheets
    df_hc = pd.read_excel(xls, sheet_name="fact_headcount_monthly")
    df_pay = pd.read_excel(xls, sheet_name="fact_payroll")
    df_invoice = pd.read_excel(xls, sheet_name="fact_invoice")
    df_att = pd.read_excel(xls, sheet_name="fact_attendance_monthly")
    df_ledger = pd.read_excel(xls, sheet_name="fact_ledger") # Replaced attrition with multi-year ledger
    
    # 1. Headcount Filter
    if 'month_start_date' in df_hc.columns:
        df_hc['month_str'] = pd.to_datetime(df_hc['month_start_date']).dt.strftime('%Y-%m')
        hc_filtered = df_hc[df_hc['month_str'] == target_month]
    else:
        hc_filtered = df_hc
        
    # 2. Payroll Filter
    if 'period_end_date' in df_pay.columns:
        df_pay['month_str'] = pd.to_datetime(df_pay['period_end_date']).dt.strftime('%Y-%m')
        pay_filtered = df_pay[df_pay['month_str'] == target_month]
    else:
        pay_filtered = df_pay

    # 3. Invoice Filter (using 'invoice_date')
    if 'invoice_date' in df_invoice.columns:
        df_invoice['month_str'] = pd.to_datetime(df_invoice['invoice_date']).dt.strftime('%Y-%m')
        invoice_filtered = df_invoice[df_invoice['month_str'] == target_month]
    else:
        invoice_filtered = df_invoice.head(100)

    # 4. Attendance Filter (using 'period_end_date')
    if 'period_end_date' in df_att.columns:
        df_att['month_str'] = pd.to_datetime(df_att['period_end_date']).dt.strftime('%Y-%m')
        att_filtered = df_att[df_att['month_str'] == target_month]
    else:
        att_filtered = df_att.head(100)

    # 5. General Ledger Filter (using multi-year 'posting_period')
    if 'posting_period' in df_ledger.columns:
        ledger_filtered = df_ledger[df_ledger['posting_period'] == target_month]
    else:
        ledger_filtered = df_ledger.head(100)

    output_filename = f"PulseIQ_Monthly_Report_{target_month}.xlsx"
    
    with pd.ExcelWriter(output_filename, engine='openpyxl') as writer:
        # Metadata audit stamp sheet
        meta_df = pd.DataFrame({
            "Report Parameter": ["Report Name", "Reporting Month", "Data Cut-off Date", "Generated Timestamp"],
            "Value": ["PulseIQ Executive Monthly Report Pack", target_month, f"{target_month}-30", pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")]
        })
        meta_df.to_excel(writer, sheet_name="Metadata", index=False)
        
        # Write fully filtered multi-year tables
        hc_filtered.to_excel(writer, sheet_name="fact_headcount_monthly(report)", index=False)
        pay_filtered.to_excel(writer, sheet_name="fact_payroll(report)", index=False)
        invoice_filtered.to_excel(writer, sheet_name="fact_invoices(report)", index=False)
        att_filtered.to_excel(writer, sheet_name="fact_attendance(report)", index=False)
        ledger_filtered.to_excel(writer, sheet_name="fact_general_ledger(report)", index=False)

    print(f"[SUCCESS] Multi-year filtered report successfully generated and saved to: {output_filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate PulseIQ Monthly Report Pack")
    parser.add_argument("--month", type=str, default="2026-09", help="Reporting month in YYYY-MM format")
    args = parser.parse_args()
    generate_monthly_report(args.month)