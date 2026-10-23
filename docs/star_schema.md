```mermaid
erDiagram
    dim_employee {
        int employee_key PK
        int employee_id
    }
    dim_date {
        int date_key PK
    }
    dim_department {
        int department_id PK
    }
    dim_role {
        string role_id PK
    }
    dim_leave_type {
        string leave_type_code PK
    }
    dim_account {
        string account_code PK
    }
    dim_client {
        string client_id PK
    }
    dim_vendor {
        string vendor_id PK
    }
    dim_team {
        string team_id PK
    }
    dim_sprint {
        string sprint_id PK
    }

    fact_payroll {
        int employee_key FK
        int date_key FK
        int department_id FK
        string role_id FK
    }
    fact_attendance_monthly {
        int employee_key FK
        int date_key FK
        int department_id FK
    }
    fact_leave {
        int employee_key FK
        string leave_type_code FK
        int start_date_key FK
        int end_date_key FK
    }
    fact_headcount_monthly {
        int department_id FK
        int date_key FK
    }
    fact_ledger {
        string account_code FK
        int cost_center_department_id FK
        int date_key FK
    }
    fact_invoice {
        string client_id FK
        string service_line_account FK
        int invoice_date_key FK
        int payment_date_key FK
    }
    fact_expense {
        string vendor_id FK
        string category_account FK
        int department_id FK
        int expense_date_key FK
    }
    fact_task {
        string team_id FK
        string sprint_id FK
        int assignee_employee_id FK
    }
    fact_analytics {
        int employee_id FK
        int department_id FK
        int date_key FK
    }

    dim_employee ||--o{ fact_payroll : joins
    dim_date ||--o{ fact_payroll : joins
    dim_department ||--o{ fact_payroll : joins
    dim_role ||--o{ fact_payroll : joins

    dim_employee ||--o{ fact_attendance_monthly : joins
    dim_date ||--o{ fact_attendance_monthly : joins
    dim_department ||--o{ fact_attendance_monthly : joins

    dim_employee ||--o{ fact_leave : joins
    dim_leave_type ||--o{ fact_leave : joins
    dim_date ||--o{ fact_leave : joins

    dim_department ||--o{ fact_headcount_monthly : joins
    dim_date ||--o{ fact_headcount_monthly : joins

    dim_account ||--o{ fact_ledger : joins
    dim_department ||--o{ fact_ledger : joins
    dim_date ||--o{ fact_ledger : joins

    dim_client ||--o{ fact_invoice : joins
    dim_account ||--o{ fact_invoice : joins
    dim_date ||--o{ fact_invoice : joins

    dim_vendor ||--o{ fact_expense : joins
    dim_account ||--o{ fact_expense : joins
    dim_department ||--o{ fact_expense : joins
    dim_date ||--o{ fact_expense : joins

    dim_team ||--o{ fact_task : joins
    dim_sprint ||--o{ fact_task : joins
    dim_employee ||--o{ fact_task : joins

    dim_employee ||--o{ fact_analytics : joins
    dim_department ||--o{ fact_analytics : joins
    dim_date ||--o{ fact_analytics : joins