```mermaid
erDiagram
    dim_employee {
        int employee_key PK
        int employee_id
        string full_name
        string role_id
    }

    dim_date {
        int date_key PK
        int year
        int month
    }

    dim_department {
        int department_id PK
        string department_name
    }

    dim_role {
        string role_id PK
        string role_title
    }

    dim_leave_type {
        string leave_type_code PK
        string leave_description
    }

    fact_payroll {
        int employee_key FK
        int date_key FK
        int department_id FK
        string role_id FK
        float net_pay
    }

    fact_attendance_monthly {
        int employee_key FK
        int date_key FK
        int department_id FK
        int days_present
    }

    fact_leave {
        int employee_key FK
        string leave_type_code FK
        int start_date_key FK
        int end_date_key FK
    }

    dim_employee ||--o{ fact_payroll : earns
    dim_date ||--o{ fact_payroll : recorded_at
    dim_department ||--o{ fact_payroll : assigned_to
    dim_role ||--o{ fact_payroll : classified_by

    dim_employee ||--o{ fact_attendance_monthly : logs
    dim_date ||--o{ fact_attendance_monthly : occurs_in
    dim_department ||--o{ fact_attendance_monthly : department_at_time

    dim_employee ||--o{ fact_leave : takes
    dim_leave_type ||--o{ fact_leave : is_type