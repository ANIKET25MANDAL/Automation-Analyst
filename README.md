# Workflow Automation & Analytics System

## System Overview

A comprehensive automation and analytics platform covering Google Sheets automation, Power BI dashboards, Excel VBA workflows, MIS reporting, and data transformation pipelines for all business departments.

---

## Project Structure

```
Automation Analyst/
│
├── Google Apps Scripts/
│   ├── SheetAutomation_Core.gs           # Master automation: setup, validation, approvals, triggers
│   └── Departments/
│       └── DepartmentAutomation.gs       # Per-dept data collection, SLA, alerts, procurement
│
├── Power BI/
│   ├── DAX Measures/
│   │   └── AllDepartmentMeasures.dax     # All KPI measures for Sales, HR, Finance, Inventory, Service, Production
│   ├── RLS/
│   │   └── RowLevelSecurity_Roles.dax    # Role-based data filters for every user type
│   └── Reports/
│       └── ReportDesignGuide.md          # Dashboard page layouts, visuals, drill-down, mobile config
│
├── Excel Templates/
│   └── Approvals/
│       └── ApprovalWorkflow.bas          # VBA approval workflow, protection, email, audit log, MIS
│
├── MIS Reports/
│   ├── MISReportGenerator.py             # Daily/weekly/monthly KPI aggregation + Excel export
│   └── Templates/
│       └── MISEmailTemplates.py          # Styled HTML email templates for all report types
│
├── Data Utilities/
│   ├── DataCleaningTransformation.gs     # Apps Script: dedupe, outliers, pivots, data profiling
│   └── Transformations/
│       └── DataTransformationPipeline.py # Python: full ETL pipeline per department
│
└── Dashboards/
    └── BusinessDashboard.html            # Standalone interactive HTML dashboard (Chart.js)
```

---

## Modules

### 1 — Google Apps Script (`SheetAutomation_Core.gs`)

**Setup**: Run `setupAllSheets()` once to create all sheets with headers, dropdowns, formulas, conditional formatting, and protected headers.

**Automation Menu** (appears in Google Sheets):
- Setup All Sheets
- Run Validations
- Send Daily Report
- Process Approvals
- Refresh Dashboards

**Triggers** — run `createTriggers()` once:
| Trigger | Schedule |
|---------|----------|
| `sendDailyReport` | Every day at 8 AM |
| `runAllValidations` | Every day at 7 AM |
| `checkLowStockBatch` | Every 4 hours |
| `generateWeeklyReport` | Every Monday 8 AM |

**Sheets Created**: Sales, HR, Finance, Inventory, Service, Production, Approvals, AuditLog

---

### 2 — Department Automation (`DepartmentAutomation.gs`)

| Function | What it does |
|----------|-------------|
| `runSalesAutomation()` | Daily revenue summary by rep/region, flags negatives |
| `runHRAutomation()` | Appraisal alerts, low leave warnings, monthly HR report |
| `runFinanceAutomation()` | P&L summary, pending approval alert |
| `runServiceAutomation()` | SLA breach detection, auto-escalate critical tickets |
| `runProductionAutomation()` | Low efficiency alert, row-level color coding |
| `runProcurementChecks()` | Reorder list email to procurement team |

---

### 3 — Power BI (`AllDepartmentMeasures.dax`)

**Key Measures by Department**:

| Dept | Key Measures |
|------|-------------|
| Sales | `Total Revenue`, `Revenue MTD/YTD`, `Revenue MOM %`, `Sales Target Achieved %` |
| Service | `Resolution Rate %`, `SLA Compliance %`, `CSAT Score`, `Avg TAT Days` |
| HR | `Attrition Rate %`, `Total Payroll`, `Appraisals Due`, `Headcount by Dept` |
| Finance | `Net Profit`, `Profit Margin %`, `Income/Expense YTD` |
| Inventory | `Total Stock Value`, `Stock Adequacy %`, `Low Stock Items`, `Inventory Health` |
| Production | `Avg Efficiency %`, `Defect Rate %`, `OEE`, `Total Downtime Hours` |
| Management | `Overall Business Health Score`, `Business Health Label` |

**DateTable** — Calculated table included with Year, Quarter, Month, Week, Day, Financial Year columns.

---

### 4 — Power BI RLS (`RowLevelSecurity_Roles.dax`)

| Role | Access |
|------|--------|
| Sales_Rep | Own records only |
| Sales_Manager | Own region only |
| HR_Officer | HR dept data |
| HR_Manager | All employee records |
| Finance_Officer | Own department transactions |
| Finance_Manager | All finance data |
| Department_Head | Own dept across all tables |
| Service_Agent | Assigned tickets only |
| Production_Supervisor | Own shift only |
| Management | Full access, all tables |

**UserRoles table required**: Email \| Department \| Region \| Shift \| Category \| Role

---

### 5 — Excel VBA (`ApprovalWorkflow.bas`)

**Paste into**: Excel VBA Editor (`Alt+F11`) → Module

| Sub | Purpose |
|-----|---------|
| `Workbook_Open()` | Auto-setup on open: protect sheets, highlight pending rows |
| `HandleStatusChange()` | Color-codes row + sends Outlook email on status change |
| `SetupProtection()` | Locks header rows and ID columns on all sheets |
| `SetupAllValidations()` | Applies data validation rules to Sales, Finance, Inventory |
| `GenerateMISReport()` | Creates a summary sheet with row counts per department |
| `LogChange()` | Writes every edit to AuditLog sheet |

**Default Protection Password**: `Admin@123` — change in code before use.

---

### 6 — MIS Report Generator (`MISReportGenerator.py`)

**Requirements**:
```
pip install pandas openpyxl
```

**Data Setup**: Place CSV files in `./data/` folder:
- `sales_data.csv`, `hr_data.csv`, `finance_data.csv`
- `inventory_data.csv`, `service_data.csv`, `production_data.csv`

**Usage**:
```python
python MISReportGenerator.py
```

**Output**: Excel files in `./reports/` folder:
- `MIS_Daily_YYYYMMDD.xlsx`
- `MIS_Weekly_WNN_YYYY.xlsx`
- `MIS_Monthly_MMMM_YYYY.xlsx`

**Schedule with Task Scheduler (Windows)**:
```
Task: Daily MIS
Program: python
Arguments: C:\path\to\MISReportGenerator.py
Trigger: Daily 7:30 AM
```

---

### 7 — Data Transformation Pipeline (`DataTransformationPipeline.py`)

**Per-department transforms**:
| Department | Key Operations |
|-----------|---------------|
| Sales | Text clean, date features, outlier detection, revenue bands |
| HR | Tenure calc, salary outliers, status defaults |
| Finance | Voucher deduplication, IQR outlier detection |
| Inventory | Stock status classification (In Stock/Low/OOS) |
| Service | SLA limit mapping, breach flag |
| Production | Efficiency recalc, defect rate, quality banding |

**Usage**:
```python
from DataTransformationPipeline import run_full_pipeline, profile_dataframe
import pandas as pd

data = {
    "Sales": pd.read_csv("sales_data.csv"),
    "HR": pd.read_csv("hr_data.csv"),
    # ...
}
cleaned = run_full_pipeline(data)
profile_dataframe(cleaned["Sales"], "Sales")
```

---

### 8 — Interactive Dashboard (`BusinessDashboard.html`)

**Open in any browser** — no server required.

**Pages**: Management, Sales, Service, HR, Finance, Inventory, Production

**Charts**: Line, Bar, Doughnut, Radar, Clustered Bar

**To connect to live data**: Replace the `DATA` and `KPIs` objects in the `<script>` section with a `fetch()` call to your API or a JSON file.

---

## Column Reference — Expected CSV Headers

| File | Required Columns |
|------|-----------------|
| sales_data.csv | Date, Rep Name, Region, Product, Category, Qty, Unit Price, Total, Status |
| hr_data.csv | Emp ID, Name, Department, Designation, Join Date, Salary, Leave Balance, Status, Appraisal Due |
| finance_data.csv | Date, Voucher No, Type, Department, Account Head, Amount, Tax, Net Amount, Approved By, Status |
| inventory_data.csv | SKU, Item Name, Category, Stock In, Stock Out, Current Stock, Reorder Level, Unit Cost, Total Value, Status |
| service_data.csv | Ticket ID, Date, Customer, Issue Type, Priority, Assigned To, Status, Resolution, TAT (Days), Satisfaction |
| production_data.csv | Date, Batch No, Product, Target Qty, Actual Qty, Defects, Efficiency %, Downtime (Hrs), Shift, Status |

---

## Quick Start Checklist

- [ ] Open Google Sheet → Run `setupAllSheets()` → Run `createTriggers()`
- [ ] Set email addresses in `CONFIG.EMAIL` in `SheetAutomation_Core.gs`
- [ ] Import `.dax` files into Power BI Desktop under Modeling
- [ ] Create `UserRoles` table in Power BI and assign RLS roles in Manage Roles
- [ ] Paste `ApprovalWorkflow.bas` into Excel VBA → run `Workbook_Open()`
- [ ] Place CSVs in `./data/` → run `python MISReportGenerator.py`
- [ ] Open `BusinessDashboard.html` in browser
