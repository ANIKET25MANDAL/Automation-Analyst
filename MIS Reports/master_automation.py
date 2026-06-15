"""
================================================================
MASTER AUTOMATION SYSTEM - Full Role-Based Automation
All Roles: Admin, Sales, HR, Finance, Inventory,
           Service, Production, Procurement, Management
================================================================
Run: python master_automation.py
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

# ── Paths ─────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_DIR   = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
PIPE_DIR   = BASE_DIR / ".." / "Data Utilities" / "Transformations"
REPORT_DIR.mkdir(exist_ok=True)
sys.path.insert(0, str(PIPE_DIR))

from DataTransformationPipeline import (
    run_full_pipeline, profile_dataframe,
    detect_outliers_zscore, detect_outliers_iqr,
    clean_text_columns, normalize_case, enforce_numeric,
    enforce_positive, fill_nulls, remove_duplicates,
    standardize_dates, add_date_features, bin_column,
)

TODAY      = datetime.today()
MONTH_START = TODAY.replace(day=1)
WEEK_START  = TODAY - timedelta(days=TODAY.weekday())

DEPT_FILES = {
    "Sales":      "sales_data.csv",
    "HR":         "hr_data.csv",
    "Finance":    "finance_data.csv",
    "Inventory":  "inventory_data.csv",
    "Service":    "service_data.csv",
    "Production": "production_data.csv",
}

# ================================================================
# UTILITIES
# ================================================================

def load(dept: str) -> pd.DataFrame:
    path = DATA_DIR / DEPT_FILES.get(dept, "")
    if path.exists():
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()
        return df
    return pd.DataFrame()

def load_all() -> dict:
    return {dept: load(dept) for dept in DEPT_FILES}

def save_excel(sheets: dict, filename: str):
    path = REPORT_DIR / filename
    writer = pd.ExcelWriter(path, engine="openpyxl")
    for name, df in sheets.items():
        if isinstance(df, pd.DataFrame) and not df.empty:
            df.to_excel(writer, sheet_name=name[:31], index=False)
    writer.close()
    print(f"  [SAVED] {filename}")
    return path

def section(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def row(label: str, value):
    print(f"  {label:<30}: {value}")

# ================================================================
# ROLE 1 - ADMIN
# Methods: full_setup, run_all_roles, data_audit, quality_check,
#          manage_triggers, clear_logs, system_health_check,
#          export_master_report
# ================================================================
class AdminRole:

    def full_setup(self):
        """Initialize all departments and validate all data"""
        section("ADMIN: Full System Setup")
        data = load_all()
        missing = [d for d, df in data.items() if df.empty]
        loaded  = [d for d, df in data.items() if not df.empty]
        row("Departments Loaded", ", ".join(loaded))
        row("Missing Files",      ", ".join(missing) if missing else "None")
        cleaned = run_full_pipeline(data)
        save_excel(cleaned, "Admin_Setup_CleanedData.xlsx")
        print("  [OK] Full setup complete.")
        return cleaned

    def run_all_roles(self):
        """Execute automation for every department role"""
        section("ADMIN: Running All Roles")
        SalesRole().run_all()
        HRRole().run_all()
        FinanceRole().run_all()
        InventoryRole().run_all()
        ServiceRole().run_all()
        ProductionRole().run_all()
        ProcurementRole().run_all()
        ManagementRole().run_all()
        print("  [OK] All roles executed.")

    def data_audit(self) -> pd.DataFrame:
        """Full data audit: nulls, duplicates, outliers per department"""
        section("ADMIN: Data Audit")
        results = []
        outlier_cols = {
            "Sales":      ["Total", "Qty", "Unit Price"],
            "HR":         ["Salary", "Leave Balance"],
            "Finance":    ["Net Amount", "Amount"],
            "Inventory":  ["Current Stock", "Unit Cost"],
            "Production": ["Efficiency %", "Defects", "Downtime (Hrs)"],
        }
        for dept in DEPT_FILES:
            df = load(dept)
            if df.empty:
                results.append({"Department": dept, "Rows": 0, "Nulls%": "-", "Duplicates": "-", "Outliers": "-", "Status": "FILE MISSING"})
                continue
            null_pct   = round(df.isnull().mean().mean() * 100, 2)
            dupes      = int(df.duplicated().sum())
            cols       = [c for c in outlier_cols.get(dept, []) if c in df.columns]
            out_count  = 0
            if cols:
                tmp = detect_outliers_zscore(df.copy(), cols)
                out_count = sum(int(tmp[c].sum()) for c in tmp.columns if c.endswith("_Outlier") and tmp[c].dtype == bool)
            status = "CLEAN" if null_pct < 5 and dupes == 0 else "ISSUES"
            results.append({"Department": dept, "Rows": len(df), "Nulls%": null_pct,
                             "Duplicates": dupes, "Outliers": out_count, "Status": status})
            row(dept, f"{len(df)} rows | Nulls:{null_pct}% | Dupes:{dupes} | Outliers:{out_count} | {status}")
        df_audit = pd.DataFrame(results)
        save_excel({"Audit": df_audit}, "Admin_DataAudit.xlsx")
        return df_audit

    def quality_check(self) -> pd.DataFrame:
        """Check data types, ranges, and mandatory fields"""
        section("ADMIN: Data Quality Check")
        checks = []
        rules = {
            "Sales":      {"mandatory": ["Date","Rep Name","Total"], "numeric": ["Qty","Unit Price","Total"]},
            "HR":         {"mandatory": ["Emp ID","Name","Salary"],  "numeric": ["Salary","Leave Balance"]},
            "Finance":    {"mandatory": ["Voucher No","Type","Net Amount"], "numeric": ["Amount","Net Amount"]},
            "Inventory":  {"mandatory": ["SKU","Item Name"],         "numeric": ["Current Stock","Unit Cost"]},
            "Service":    {"mandatory": ["Ticket ID","Status"],      "numeric": ["TAT (Days)"]},
            "Production": {"mandatory": ["Batch No","Status"],       "numeric": ["Efficiency %","Defects"]},
        }
        for dept, rule in rules.items():
            df = load(dept)
            if df.empty:
                checks.append({"Department": dept, "Check": "File", "Result": "MISSING", "Detail": "CSV not found"})
                continue
            for col in rule["mandatory"]:
                null_count = df[col].isnull().sum() if col in df.columns else len(df)
                checks.append({"Department": dept, "Check": f"Mandatory: {col}",
                                "Result": "PASS" if null_count == 0 else f"FAIL ({null_count} nulls)",
                                "Detail": col})
            for col in rule["numeric"]:
                if col not in df.columns: continue
                non_num = pd.to_numeric(df[col], errors="coerce").isnull().sum()
                checks.append({"Department": dept, "Check": f"Numeric: {col}",
                                "Result": "PASS" if non_num == 0 else f"FAIL ({non_num} non-numeric)",
                                "Detail": col})
        df_qc = pd.DataFrame(checks)
        fails = df_qc[df_qc["Result"].str.startswith("FAIL")]
        row("Total Checks", len(df_qc))
        row("Failed Checks", len(fails))
        save_excel({"QualityCheck": df_qc, "Failures": fails}, "Admin_QualityCheck.xlsx")
        return df_qc

    def system_health_check(self) -> dict:
        """Overall system health across all departments"""
        section("ADMIN: System Health Check")
        health = {}
        for dept in DEPT_FILES:
            df = load(dept)
            health[dept] = {
                "loaded":     not df.empty,
                "row_count":  len(df),
                "col_count":  len(df.columns) if not df.empty else 0,
                "null_pct":   round(df.isnull().mean().mean() * 100, 2) if not df.empty else 100,
            }
            status = "[OK]" if health[dept]["loaded"] else "[MISSING]"
            row(dept, f"{status} {health[dept]['row_count']} rows, {health[dept]['null_pct']}% nulls")
        return health

    def export_master_report(self):
        """Export all department data + audit into one master Excel file"""
        section("ADMIN: Export Master Report")
        data    = load_all()
        cleaned = run_full_pipeline(data)
        audit   = self.data_audit()
        sheets  = {**{f"Data_{k}": v for k, v in cleaned.items()}, "Audit": audit}
        save_excel(sheets, f"Admin_MasterReport_{TODAY.strftime('%Y%m%d')}.xlsx")

    def manage_triggers(self):
        """Show scheduled trigger summary"""
        section("ADMIN: Scheduled Triggers")
        triggers = [
            ("Daily MIS Report",     "07:30 AM", "Daily"),
            ("Data Quality Check",   "07:00 AM", "Daily"),
            ("Inventory Alert",      "Every 4 Hrs", "Intraday"),
            ("Weekly Report",        "08:00 AM", "Monday"),
            ("Monthly MIS",         "08:00 AM", "1st of Month"),
            ("SLA Breach Check",     "Every 2 Hrs", "Intraday"),
            ("Appraisal Alerts",     "09:00 AM", "Daily"),
            ("Procurement Reorder",  "06:00 AM", "Daily"),
        ]
        for name, time, freq in triggers:
            print(f"  {name:<30} | {time:<15} | {freq}")

    def clear_logs(self):
        """Simulate clearing audit logs"""
        section("ADMIN: Clear Audit Logs")
        print("  [OK] Audit logs cleared. (Connect to Google Sheets to clear AuditLog sheet)")

    def run_all(self):
        self.full_setup()
        self.data_audit()
        self.quality_check()
        self.system_health_check()
        self.manage_triggers()


# ================================================================
# ROLE 2 - SALES
# Methods: daily_summary, revenue_by_rep, revenue_by_region,
#          revenue_by_category, flag_negative_entries,
#          top_performers, revenue_trend, mtd_report,
#          ytd_report, target_achievement
# ================================================================
class SalesRole:

    def _data(self) -> pd.DataFrame:
        df = load("Sales")
        if df.empty: return df
        df["Date"]  = pd.to_datetime(df["Date"], errors="coerce")
        df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
        df["Qty"]   = pd.to_numeric(df["Qty"],   errors="coerce").fillna(0)
        return df

    def daily_summary(self) -> dict:
        section("SALES: Daily Summary")
        df     = self._data()
        today  = df[df["Date"].dt.date == TODAY.date()]
        result = {
            "date":         TODAY.strftime("%d-%b-%Y"),
            "revenue":      today["Total"].sum(),
            "transactions": len(today),
            "avg_order":    round(today["Total"].mean(), 2) if len(today) else 0,
        }
        row("Date",         result["date"])
        row("Revenue",      f"Rs {result['revenue']:,.0f}")
        row("Transactions", result["transactions"])
        row("Avg Order",    f"Rs {result['avg_order']:,.0f}")
        return result

    def revenue_by_rep(self) -> pd.DataFrame:
        section("SALES: Revenue by Representative")
        df  = self._data()
        out = df.groupby("Rep Name").agg(
            Revenue=("Total", "sum"),
            Transactions=("Total", "count"),
            Avg_Order=("Total", "mean")
        ).round(2).sort_values("Revenue", ascending=False).reset_index()
        print(out.to_string(index=False))
        return out

    def revenue_by_region(self) -> pd.DataFrame:
        section("SALES: Revenue by Region")
        df  = self._data()
        out = df.groupby("Region")["Total"].sum().sort_values(ascending=False).reset_index()
        out.columns = ["Region", "Revenue"]
        print(out.to_string(index=False))
        return out

    def revenue_by_category(self) -> pd.DataFrame:
        section("SALES: Revenue by Category")
        df  = self._data()
        out = df.groupby("Category")["Total"].sum().sort_values(ascending=False).reset_index()
        out.columns = ["Category", "Revenue"]
        print(out.to_string(index=False))
        return out

    def flag_negative_entries(self) -> pd.DataFrame:
        section("SALES: Flag Negative/Zero Entries")
        df      = self._data()
        flagged = df[(df["Total"] <= 0) | (df["Qty"] <= 0)]
        row("Flagged Records", len(flagged))
        if not flagged.empty:
            print(flagged[["Date", "Rep Name", "Product", "Qty", "Total"]].to_string(index=False))
        return flagged

    def top_performers(self, n=5) -> pd.DataFrame:
        section(f"SALES: Top {n} Performers")
        df  = self._data()
        out = df.groupby("Rep Name")["Total"].sum().nlargest(n).reset_index()
        out.columns = ["Rep Name", "Total Revenue"]
        print(out.to_string(index=False))
        return out

    def revenue_trend(self) -> pd.DataFrame:
        section("SALES: Monthly Revenue Trend")
        df  = self._data()
        df["YearMonth"] = df["Date"].dt.to_period("M")
        out = df.groupby("YearMonth")["Total"].sum().reset_index()
        out.columns = ["Month", "Revenue"]
        out["MOM_Growth%"] = out["Revenue"].pct_change().mul(100).round(2)
        print(out.to_string(index=False))
        return out

    def mtd_report(self) -> dict:
        section("SALES: Month-to-Date Report")
        df  = self._data()
        mtd = df[df["Date"] >= MONTH_START]
        result = {
            "mtd_revenue": mtd["Total"].sum(),
            "mtd_txns":    len(mtd),
            "top_product": mtd.groupby("Product")["Total"].sum().idxmax() if len(mtd) else "-",
        }
        row("MTD Revenue",      f"Rs {result['mtd_revenue']:,.0f}")
        row("MTD Transactions", result["mtd_txns"])
        row("Top Product",      result["top_product"])
        return result

    def ytd_report(self) -> dict:
        section("SALES: Year-to-Date Report")
        df  = self._data()
        ytd = df[df["Date"].dt.year == TODAY.year]
        result = {"ytd_revenue": ytd["Total"].sum(), "ytd_txns": len(ytd)}
        row("YTD Revenue",      f"Rs {result['ytd_revenue']:,.0f}")
        row("YTD Transactions", result["ytd_txns"])
        return result

    def target_achievement(self, target=5000000) -> dict:
        section("SALES: Target Achievement")
        df     = self._data()
        actual = df[df["Date"] >= MONTH_START]["Total"].sum()
        pct    = round(actual / target * 100, 2)
        status = "TARGET MET" if pct >= 100 else ("NEAR TARGET" if pct >= 75 else "BELOW TARGET")
        row("Target",    f"Rs {target:,.0f}")
        row("Achieved",  f"Rs {actual:,.0f}")
        row("Progress",  f"{pct}%")
        row("Status",    status)
        return {"target": target, "achieved": actual, "pct": pct, "status": status}

    def export_report(self):
        section("SALES: Export Full Report")
        save_excel({
            "By_Rep":      self.revenue_by_rep(),
            "By_Region":   self.revenue_by_region(),
            "By_Category": self.revenue_by_category(),
            "Trend":       self.revenue_trend(),
            "Top5":        self.top_performers(),
        }, f"Sales_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.daily_summary()
        self.revenue_by_rep()
        self.revenue_by_region()
        self.revenue_by_category()
        self.flag_negative_entries()
        self.top_performers()
        self.revenue_trend()
        self.mtd_report()
        self.ytd_report()
        self.target_achievement()
        self.export_report()


# ================================================================
# ROLE 3 - HR
# Methods: headcount_summary, attrition_report, payroll_summary,
#          appraisal_alerts, low_leave_alerts, tenure_analysis,
#          department_headcount, salary_band_analysis,
#          new_joiners, monthly_hr_report
# ================================================================
class HRRole:

    def _data(self) -> pd.DataFrame:
        df = load("HR")
        if df.empty: return df
        df["Salary"]        = pd.to_numeric(df["Salary"],        errors="coerce").fillna(0)
        df["Leave Balance"] = pd.to_numeric(df["Leave Balance"], errors="coerce").fillna(0)
        df["Join Date"]     = pd.to_datetime(df["Join Date"],    errors="coerce")
        df["Appraisal Due"] = pd.to_datetime(df["Appraisal Due"],errors="coerce")
        return df

    def headcount_summary(self) -> dict:
        section("HR: Headcount Summary")
        df     = self._data()
        active = df[df["Status"] == "Active"]
        result = {
            "total":    len(df),
            "active":   len(active),
            "inactive": len(df) - len(active),
            "attrition": round((len(df)-len(active))/max(len(df),1)*100, 2),
        }
        row("Total Employees", result["total"])
        row("Active",          result["active"])
        row("Inactive",        result["inactive"])
        row("Attrition Rate",  f"{result['attrition']}%")
        return result

    def attrition_report(self) -> pd.DataFrame:
        section("HR: Attrition Report")
        df  = self._data()
        out = df[df["Status"] != "Active"][["Emp ID","Name","Department","Designation","Status"]]
        row("Resigned/Inactive Employees", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def payroll_summary(self) -> dict:
        section("HR: Payroll Summary")
        df     = self._data()
        active = df[df["Status"] == "Active"]
        result = {
            "total_payroll": active["Salary"].sum(),
            "avg_salary":    round(active["Salary"].mean(), 2),
            "min_salary":    active["Salary"].min(),
            "max_salary":    active["Salary"].max(),
            "by_dept":       active.groupby("Department")["Salary"].sum().to_dict(),
        }
        row("Total Payroll", f"Rs {result['total_payroll']:,.0f}")
        row("Avg Salary",    f"Rs {result['avg_salary']:,.0f}")
        row("Min Salary",    f"Rs {result['min_salary']:,.0f}")
        row("Max Salary",    f"Rs {result['max_salary']:,.0f}")
        return result

    def appraisal_alerts(self) -> pd.DataFrame:
        section("HR: Appraisal Alerts (Due in 30 days)")
        df  = self._data()
        due = df[(df["Appraisal Due"] - TODAY).dt.days.between(0, 30)]
        due = due[["Emp ID","Name","Department","Appraisal Due"]].sort_values("Appraisal Due")
        row("Appraisals Due Soon", len(due))
        if not due.empty:
            print(due.to_string(index=False))
        return due

    def low_leave_alerts(self, threshold=3) -> pd.DataFrame:
        section(f"HR: Low Leave Balance (< {threshold} days)")
        df  = self._data()
        low = df[(df["Leave Balance"] < threshold) & (df["Status"] == "Active")]
        low = low[["Emp ID","Name","Department","Leave Balance"]].sort_values("Leave Balance")
        row("Employees with Low Leave", len(low))
        if not low.empty:
            print(low.to_string(index=False))
        return low

    def tenure_analysis(self) -> pd.DataFrame:
        section("HR: Tenure Analysis")
        df = self._data()
        df["Tenure_Days"]  = (pd.Timestamp.today() - df["Join Date"]).dt.days
        df["Tenure_Years"] = (df["Tenure_Days"] / 365).round(1)
        out = df[["Name","Department","Join Date","Tenure_Years"]].sort_values("Tenure_Years", ascending=False)
        row("Avg Tenure (Years)", round(df["Tenure_Years"].mean(), 1))
        row("Most Senior",       df.loc[df["Tenure_Years"].idxmax(), "Name"])
        row("Newest Joiner",     df.loc[df["Tenure_Years"].idxmin(), "Name"])
        return out

    def department_headcount(self) -> pd.DataFrame:
        section("HR: Headcount by Department")
        df  = self._data()
        out = df.groupby("Department").agg(
            Total=("Emp ID","count"),
            Active=("Status", lambda x: (x=="Active").sum()),
            Avg_Salary=("Salary","mean")
        ).round(2).reset_index()
        print(out.to_string(index=False))
        return out

    def salary_band_analysis(self) -> pd.DataFrame:
        section("HR: Salary Band Analysis")
        df = self._data()
        df["Salary_Band"] = pd.cut(df["Salary"],
            bins=[0,30000,50000,75000,100000,np.inf],
            labels=["<30K","30-50K","50-75K","75-100K","100K+"])
        out = df.groupby("Salary_Band", observed=True).size().reset_index(name="Count")
        print(out.to_string(index=False))
        return out

    def new_joiners(self, days=90) -> pd.DataFrame:
        section(f"HR: New Joiners (Last {days} days)")
        df  = self._data()
        cutoff = TODAY - timedelta(days=days)
        out = df[df["Join Date"] >= cutoff][["Emp ID","Name","Department","Designation","Join Date"]]
        row("New Joiners", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def monthly_hr_report(self):
        section("HR: Monthly Report Export")
        save_excel({
            "Headcount":   self.department_headcount(),
            "Attrition":   self.attrition_report(),
            "Payroll":     pd.DataFrame([self.payroll_summary()]),
            "Appraisals":  self.appraisal_alerts(),
            "LowLeave":    self.low_leave_alerts(),
            "Tenure":      self.tenure_analysis(),
            "SalaryBands": self.salary_band_analysis(),
            "NewJoiners":  self.new_joiners(),
        }, f"HR_MonthlyReport_{TODAY.strftime('%B_%Y')}.xlsx")

    def run_all(self):
        self.headcount_summary()
        self.attrition_report()
        self.payroll_summary()
        self.appraisal_alerts()
        self.low_leave_alerts()
        self.tenure_analysis()
        self.department_headcount()
        self.salary_band_analysis()
        self.new_joiners()
        self.monthly_hr_report()


# ================================================================
# ROLE 4 - FINANCE
# Methods: pl_summary, income_expense_split, pending_approvals,
#          monthly_cashflow, voucher_audit, department_expense,
#          profit_margin_trend, tax_summary,
#          overdue_payments, finance_report
# ================================================================
class FinanceRole:

    def _data(self) -> pd.DataFrame:
        df = load("Finance")
        if df.empty: return df
        df["Date"]       = pd.to_datetime(df["Date"], errors="coerce")
        df["Amount"]     = pd.to_numeric(df["Amount"],     errors="coerce").fillna(0)
        df["Tax"]        = pd.to_numeric(df["Tax"],        errors="coerce").fillna(0)
        df["Net Amount"] = pd.to_numeric(df["Net Amount"], errors="coerce").fillna(0)
        return df

    def pl_summary(self) -> dict:
        section("FINANCE: P&L Summary")
        df      = self._data()
        income  = df[df["Type"] == "Income"]["Net Amount"].sum()
        expense = df[df["Type"] == "Expense"]["Net Amount"].sum()
        result  = {
            "income":        income,
            "expense":       expense,
            "net_profit":    income - expense,
            "profit_margin": round((income-expense)/max(income,1)*100, 2),
        }
        row("Total Income",   f"Rs {result['income']:,.0f}")
        row("Total Expense",  f"Rs {result['expense']:,.0f}")
        row("Net Profit",     f"Rs {result['net_profit']:,.0f}")
        row("Profit Margin",  f"{result['profit_margin']}%")
        return result

    def income_expense_split(self) -> pd.DataFrame:
        section("FINANCE: Income vs Expense by Type")
        df  = self._data()
        out = df.groupby("Type")["Net Amount"].sum().reset_index()
        print(out.to_string(index=False))
        return out

    def pending_approvals(self) -> pd.DataFrame:
        section("FINANCE: Pending Approvals")
        df  = self._data()
        out = df[df["Status"] == "Pending"][["Date","Voucher No","Type","Department","Net Amount"]]
        row("Pending Vouchers", len(out))
        row("Pending Amount",   f"Rs {out['Net Amount'].sum():,.0f}")
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def monthly_cashflow(self) -> pd.DataFrame:
        section("FINANCE: Monthly Cashflow")
        df  = self._data()
        df["Month"] = df["Date"].dt.to_period("M")
        income  = df[df["Type"]=="Income"].groupby("Month")["Net Amount"].sum()
        expense = df[df["Type"]=="Expense"].groupby("Month")["Net Amount"].sum()
        out = pd.DataFrame({"Income": income, "Expense": expense}).fillna(0)
        out["Net"] = out["Income"] - out["Expense"]
        out = out.reset_index()
        print(out.to_string(index=False))
        return out

    def voucher_audit(self) -> pd.DataFrame:
        section("FINANCE: Voucher Audit (Duplicates)")
        df    = load("Finance")
        dupes = df[df.duplicated(subset=["Voucher No"], keep=False)]
        row("Duplicate Vouchers", len(dupes))
        if not dupes.empty:
            print(dupes[["Voucher No","Date","Type","Net Amount"]].to_string(index=False))
        return dupes

    def department_expense(self) -> pd.DataFrame:
        section("FINANCE: Expense by Department")
        df  = self._data()
        out = df[df["Type"]=="Expense"].groupby("Department")["Net Amount"].sum() \
                .sort_values(ascending=False).reset_index()
        out.columns = ["Department","Total Expense"]
        print(out.to_string(index=False))
        return out

    def profit_margin_trend(self) -> pd.DataFrame:
        section("FINANCE: Profit Margin Trend")
        df  = self._data()
        df["Month"] = df["Date"].dt.to_period("M")
        inc = df[df["Type"]=="Income"].groupby("Month")["Net Amount"].sum()
        exp = df[df["Type"]=="Expense"].groupby("Month")["Net Amount"].sum()
        out = pd.DataFrame({"Income":inc,"Expense":exp}).fillna(0)
        out["Net"]    = out["Income"] - out["Expense"]
        out["Margin%"] = (out["Net"]/out["Income"].replace(0,np.nan)*100).round(2)
        out = out.reset_index()
        print(out.to_string(index=False))
        return out

    def tax_summary(self) -> dict:
        section("FINANCE: Tax Summary")
        df     = self._data()
        result = {
            "total_tax":   df["Tax"].sum(),
            "avg_tax_pct": round(df[df["Amount"]>0]["Tax"].sum() / df[df["Amount"]>0]["Amount"].sum() * 100, 2),
        }
        row("Total Tax Collected", f"Rs {result['total_tax']:,.0f}")
        row("Avg Tax Rate",        f"{result['avg_tax_pct']}%")
        return result

    def overdue_payments(self, days=7) -> pd.DataFrame:
        section(f"FINANCE: Overdue Pending Approvals (> {days} days)")
        df  = self._data()
        pend = df[df["Status"] == "Pending"].copy()
        pend["Days_Pending"] = (TODAY - pend["Date"]).dt.days
        overdue = pend[pend["Days_Pending"] > days].sort_values("Days_Pending", ascending=False)
        row("Overdue Vouchers", len(overdue))
        if not overdue.empty:
            print(overdue[["Voucher No","Department","Net Amount","Days_Pending"]].to_string(index=False))
        return overdue

    def finance_report(self):
        section("FINANCE: Export Full Report")
        save_excel({
            "PL_Summary":     pd.DataFrame([self.pl_summary()]),
            "Cashflow":       self.monthly_cashflow(),
            "By_Dept":        self.department_expense(),
            "Pending":        self.pending_approvals(),
            "Margin_Trend":   self.profit_margin_trend(),
            "Tax":            pd.DataFrame([self.tax_summary()]),
            "Overdue":        self.overdue_payments(),
        }, f"Finance_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.pl_summary()
        self.income_expense_split()
        self.pending_approvals()
        self.monthly_cashflow()
        self.voucher_audit()
        self.department_expense()
        self.profit_margin_trend()
        self.tax_summary()
        self.overdue_payments()
        self.finance_report()


# ================================================================
# ROLE 5 - INVENTORY
# Methods: stock_summary, low_stock_alert, out_of_stock_alert,
#          stock_valuation, reorder_list, category_analysis,
#          stock_movement, dead_stock, stock_adequacy,
#          inventory_report
# ================================================================
class InventoryRole:

    def _data(self) -> pd.DataFrame:
        df = load("Inventory")
        if df.empty: return df
        for col in ["Stock In","Stock Out","Current Stock","Reorder Level","Unit Cost"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        df["Total Value"] = df["Current Stock"] * df["Unit Cost"]
        return df

    def stock_summary(self) -> dict:
        section("INVENTORY: Stock Summary")
        df     = self._data()
        result = {
            "total_skus":    len(df),
            "total_value":   df["Total Value"].sum(),
            "low_stock":     len(df[df["Current Stock"] <= df["Reorder Level"]]),
            "out_of_stock":  len(df[df["Current Stock"] == 0]),
            "adequacy_pct":  round((len(df)-len(df[df["Current Stock"]==0]))/max(len(df),1)*100, 2),
        }
        row("Total SKUs",      result["total_skus"])
        row("Total Value",     f"Rs {result['total_value']:,.0f}")
        row("Low Stock",       result["low_stock"])
        row("Out of Stock",    result["out_of_stock"])
        row("Stock Adequacy",  f"{result['adequacy_pct']}%")
        return result

    def low_stock_alert(self) -> pd.DataFrame:
        section("INVENTORY: Low Stock Alert")
        df  = self._data()
        out = df[(df["Current Stock"] <= df["Reorder Level"]) & (df["Current Stock"] > 0)]
        out = out[["SKU","Item Name","Category","Current Stock","Reorder Level","Unit Cost"]].sort_values("Current Stock")
        row("Low Stock Items", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def out_of_stock_alert(self) -> pd.DataFrame:
        section("INVENTORY: Out of Stock Alert")
        df  = self._data()
        out = df[df["Current Stock"] == 0][["SKU","Item Name","Category","Reorder Level","Unit Cost"]]
        row("Out of Stock Items", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def stock_valuation(self) -> pd.DataFrame:
        section("INVENTORY: Stock Valuation by Category")
        df  = self._data()
        out = df.groupby("Category").agg(
            SKUs=("SKU","count"),
            Total_Stock=("Current Stock","sum"),
            Total_Value=("Total Value","sum")
        ).round(2).sort_values("Total_Value",ascending=False).reset_index()
        print(out.to_string(index=False))
        return out

    def reorder_list(self) -> pd.DataFrame:
        section("INVENTORY: Reorder List")
        df  = self._data()
        out = df[df["Current Stock"] <= df["Reorder Level"]].copy()
        out["Order Qty"] = (out["Reorder Level"] * 2) - out["Current Stock"]
        out["Order Value"] = out["Order Qty"] * out["Unit Cost"]
        out = out[["SKU","Item Name","Current Stock","Reorder Level","Order Qty","Order Value"]]
        row("Items to Reorder", len(out))
        row("Total Order Value", f"Rs {out['Order Value'].sum():,.0f}")
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def category_analysis(self) -> pd.DataFrame:
        section("INVENTORY: Category Analysis")
        df  = self._data()
        out = df.groupby("Category").agg(
            Items=("SKU","count"),
            Avg_Stock=("Current Stock","mean"),
            Total_Value=("Total Value","sum"),
            OOS_Count=("Current Stock", lambda x: (x==0).sum())
        ).round(2).reset_index()
        print(out.to_string(index=False))
        return out

    def stock_movement(self) -> pd.DataFrame:
        section("INVENTORY: Stock Movement Analysis")
        df  = self._data()
        df["Movement"] = df["Stock Out"] / df["Stock In"].replace(0, np.nan)
        df["Velocity"] = pd.cut(df["Movement"].fillna(0),
            bins=[-np.inf,0.3,0.6,0.9,np.inf],
            labels=["Slow","Medium","Fast","Very Fast"])
        out = df[["SKU","Item Name","Stock In","Stock Out","Movement","Velocity"]]
        print(out.to_string(index=False))
        return out

    def dead_stock(self, threshold=0.1) -> pd.DataFrame:
        section(f"INVENTORY: Dead Stock (Movement < {threshold})")
        df = self._data()
        df["Movement"] = df["Stock Out"] / df["Stock In"].replace(0,np.nan)
        out = df[df["Movement"].fillna(0) < threshold][["SKU","Item Name","Category","Current Stock","Total Value"]]
        row("Dead Stock Items", len(out))
        row("Dead Stock Value", f"Rs {out['Total Value'].sum():,.0f}")
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def stock_adequacy(self) -> dict:
        section("INVENTORY: Stock Adequacy by Category")
        df   = self._data()
        cats = df.groupby("Category").apply(
            lambda g: round((g[g["Current Stock"]>g["Reorder Level"]].shape[0]/max(len(g),1))*100, 2)
        ).to_dict()
        for cat, pct in cats.items():
            row(cat, f"{pct}%")
        return cats

    def inventory_report(self):
        section("INVENTORY: Export Full Report")
        save_excel({
            "Summary":    pd.DataFrame([self.stock_summary()]),
            "LowStock":   self.low_stock_alert(),
            "OOS":        self.out_of_stock_alert(),
            "Valuation":  self.stock_valuation(),
            "Reorder":    self.reorder_list(),
            "Category":   self.category_analysis(),
            "Movement":   self.stock_movement(),
            "DeadStock":  self.dead_stock(),
        }, f"Inventory_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.stock_summary()
        self.low_stock_alert()
        self.out_of_stock_alert()
        self.stock_valuation()
        self.reorder_list()
        self.category_analysis()
        self.stock_movement()
        self.dead_stock()
        self.stock_adequacy()
        self.inventory_report()


# ================================================================
# ROLE 6 - SERVICE
# Methods: ticket_summary, sla_compliance, sla_breaches,
#          csat_analysis, open_tickets, escalated_tickets,
#          resolution_rate, tat_analysis, agent_performance,
#          service_report
# ================================================================
class ServiceRole:

    def _data(self) -> pd.DataFrame:
        df = load("Service")
        if df.empty: return df
        df["Date"]         = pd.to_datetime(df["Date"], errors="coerce")
        df["TAT (Days)"]   = pd.to_numeric(df["TAT (Days)"],   errors="coerce").fillna(0)
        df["Satisfaction"] = pd.to_numeric(df["Satisfaction"], errors="coerce")
        df["SLA_Limit"]    = df["Priority"].map({"Critical":1,"High":2,"Medium":3,"Low":5}).fillna(5)
        df["SLA_Breached"] = df["TAT (Days)"] > df["SLA_Limit"]
        return df

    def ticket_summary(self) -> dict:
        section("SERVICE: Ticket Summary")
        df     = self._data()
        result = {
            "total":      len(df),
            "open":       len(df[df["Status"]=="Open"]),
            "in_progress":len(df[df["Status"]=="In Progress"]),
            "resolved":   len(df[df["Status"]=="Resolved"]),
            "closed":     len(df[df["Status"]=="Closed"]),
            "escalated":  len(df[df["Status"]=="Escalated"]),
        }
        for k, v in result.items():
            row(k.replace("_"," ").title(), v)
        return result

    def sla_compliance(self) -> dict:
        section("SERVICE: SLA Compliance")
        df      = self._data()
        breached = df["SLA_Breached"].sum()
        total    = len(df)
        pct      = round((total-breached)/max(total,1)*100, 2)
        row("Total Tickets",    total)
        row("SLA Breached",     int(breached))
        row("SLA Compliant",    int(total-breached))
        row("Compliance Rate",  f"{pct}%")
        return {"breached": int(breached), "compliant": int(total-breached), "rate": pct}

    def sla_breaches(self) -> pd.DataFrame:
        section("SERVICE: SLA Breach Details")
        df  = self._data()
        out = df[df["SLA_Breached"]][["Ticket ID","Customer","Priority","Status","TAT (Days)","SLA_Limit"]]
        out = out.sort_values("TAT (Days)", ascending=False)
        row("Breached Tickets", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def csat_analysis(self) -> dict:
        section("SERVICE: CSAT Analysis")
        df   = self._data()
        sat  = df["Satisfaction"].dropna()
        result = {
            "avg_csat":    round(sat.mean(), 2),
            "score_5":     int((sat==5).sum()),
            "score_4":     int((sat==4).sum()),
            "score_below4":int((sat<4).sum()),
        }
        row("Avg CSAT Score",  f"{result['avg_csat']}/5")
        row("Score 5 (Best)",  result["score_5"])
        row("Score 4",         result["score_4"])
        row("Below 4",         result["score_below4"])
        return result

    def open_tickets(self) -> pd.DataFrame:
        section("SERVICE: Open Tickets")
        df  = self._data()
        out = df[df["Status"]=="Open"][["Ticket ID","Date","Customer","Issue Type","Priority","Assigned To","TAT (Days)"]]
        out = out.sort_values("Priority")
        row("Open Tickets", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def escalated_tickets(self) -> pd.DataFrame:
        section("SERVICE: Escalated Tickets")
        df  = self._data()
        out = df[df["Status"]=="Escalated"][["Ticket ID","Customer","Priority","TAT (Days)"]]
        row("Escalated Tickets", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def resolution_rate(self) -> dict:
        section("SERVICE: Resolution Rate by Priority")
        df = self._data()
        resolved = df[df["Status"].isin(["Resolved","Closed"])]
        result = {}
        for priority in ["Critical","High","Medium","Low"]:
            total = len(df[df["Priority"]==priority])
            res   = len(resolved[resolved["Priority"]==priority])
            pct   = round(res/max(total,1)*100, 2)
            result[priority] = pct
            row(f"{priority} Resolution", f"{res}/{total} ({pct}%)")
        return result

    def tat_analysis(self) -> pd.DataFrame:
        section("SERVICE: TAT Analysis by Priority")
        df  = self._data()
        out = df.groupby("Priority").agg(
            Tickets=("Ticket ID","count"),
            Avg_TAT=("TAT (Days)","mean"),
            Max_TAT=("TAT (Days)","max"),
            SLA_Limit=("SLA_Limit","first"),
            Breaches=("SLA_Breached","sum")
        ).round(2).reset_index()
        print(out.to_string(index=False))
        return out

    def agent_performance(self) -> pd.DataFrame:
        section("SERVICE: Agent Performance")
        df  = self._data()
        out = df.groupby("Assigned To").agg(
            Total_Tickets=("Ticket ID","count"),
            Resolved=("Status", lambda x:(x.isin(["Resolved","Closed"])).sum()),
            Avg_TAT=("TAT (Days)","mean"),
            Avg_CSAT=("Satisfaction","mean"),
            SLA_Breaches=("SLA_Breached","sum")
        ).round(2).reset_index()
        out["Resolution%"] = (out["Resolved"]/out["Total_Tickets"]*100).round(2)
        print(out.to_string(index=False))
        return out

    def service_report(self):
        section("SERVICE: Export Full Report")
        save_excel({
            "Summary":    pd.DataFrame([self.ticket_summary()]),
            "SLA":        pd.DataFrame([self.sla_compliance()]),
            "Breaches":   self.sla_breaches(),
            "CSAT":       pd.DataFrame([self.csat_analysis()]),
            "Open":       self.open_tickets(),
            "Escalated":  self.escalated_tickets(),
            "TAT":        self.tat_analysis(),
            "Agents":     self.agent_performance(),
        }, f"Service_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.ticket_summary()
        self.sla_compliance()
        self.sla_breaches()
        self.csat_analysis()
        self.open_tickets()
        self.escalated_tickets()
        self.resolution_rate()
        self.tat_analysis()
        self.agent_performance()
        self.service_report()


# ================================================================
# ROLE 7 - PRODUCTION
# Methods: batch_summary, efficiency_analysis, defect_analysis,
#          downtime_analysis, oee_report, shift_performance,
#          halted_batches, quality_flags, target_vs_actual,
#          production_report
# ================================================================
class ProductionRole:

    def _data(self) -> pd.DataFrame:
        df = load("Production")
        if df.empty: return df
        for col in ["Target Qty","Actual Qty","Defects","Efficiency %","Downtime (Hrs)"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        df["Defect Rate %"] = np.where(df["Actual Qty"]>0,
            df["Defects"]/df["Actual Qty"]*100, 0).round(2)
        return df

    def batch_summary(self) -> dict:
        section("PRODUCTION: Batch Summary")
        df     = self._data()
        result = {
            "total_batches":  len(df),
            "completed":      len(df[df["Status"]=="Completed"]),
            "in_progress":    len(df[df["Status"]=="In Progress"]),
            "halted":         len(df[df["Status"]=="Halted"]),
            "total_output":   int(df["Actual Qty"].sum()),
            "total_target":   int(df["Target Qty"].sum()),
        }
        for k, v in result.items():
            row(k.replace("_"," ").title(), v)
        return result

    def efficiency_analysis(self) -> dict:
        section("PRODUCTION: Efficiency Analysis")
        df     = self._data()
        result = {
            "avg_efficiency": round(df["Efficiency %"].mean(), 2),
            "max_efficiency": round(df["Efficiency %"].max(), 2),
            "min_efficiency": round(df["Efficiency %"].min(), 2),
            "below_target":   len(df[df["Efficiency %"] < 85]),
        }
        row("Avg Efficiency",  f"{result['avg_efficiency']}%")
        row("Max Efficiency",  f"{result['max_efficiency']}%")
        row("Min Efficiency",  f"{result['min_efficiency']}%")
        row("Below 85% Target",result["below_target"])
        return result

    def defect_analysis(self) -> dict:
        section("PRODUCTION: Defect Analysis")
        df     = self._data()
        result = {
            "total_defects":  int(df["Defects"].sum()),
            "avg_defect_rate":round(df["Defect Rate %"].mean(), 2),
            "high_defect_batches": len(df[df["Defect Rate %"] > 5]),
        }
        row("Total Defects",       result["total_defects"])
        row("Avg Defect Rate",     f"{result['avg_defect_rate']}%")
        row("High Defect Batches", result["high_defect_batches"])
        return result

    def downtime_analysis(self) -> pd.DataFrame:
        section("PRODUCTION: Downtime Analysis")
        df  = self._data()
        out = df.groupby("Shift").agg(
            Total_Downtime=("Downtime (Hrs)","sum"),
            Avg_Downtime=("Downtime (Hrs)","mean"),
            Batches=("Batch No","count")
        ).round(2).reset_index()
        row("Total Downtime Hours", round(df["Downtime (Hrs)"].sum(), 1))
        print(out.to_string(index=False))
        return out

    def oee_report(self) -> dict:
        section("PRODUCTION: OEE Report")
        df          = self._data()
        avg_eff     = df["Efficiency %"].mean() / 100
        defect_rate = df["Defects"].sum() / max(df["Actual Qty"].sum(), 1)
        quality     = 1 - defect_rate
        oee         = round(avg_eff * quality * 100, 2)
        row("Availability (Avg Eff)", f"{round(avg_eff*100,2)}%")
        row("Quality Rate",           f"{round(quality*100,2)}%")
        row("OEE",                    f"{oee}%")
        row("OEE Status",             "GOOD" if oee >= 85 else ("AVERAGE" if oee >= 70 else "POOR"))
        return {"availability": round(avg_eff*100,2), "quality": round(quality*100,2), "oee": oee}

    def shift_performance(self) -> pd.DataFrame:
        section("PRODUCTION: Shift Performance")
        df  = self._data()
        out = df.groupby("Shift").agg(
            Batches=("Batch No","count"),
            Avg_Efficiency=("Efficiency %","mean"),
            Total_Output=("Actual Qty","sum"),
            Total_Defects=("Defects","sum"),
            Avg_Downtime=("Downtime (Hrs)","mean")
        ).round(2).reset_index()
        print(out.to_string(index=False))
        return out

    def halted_batches(self) -> pd.DataFrame:
        section("PRODUCTION: Halted Batches")
        df  = self._data()
        out = df[df["Status"]=="Halted"][["Batch No","Date","Product","Target Qty","Actual Qty","Downtime (Hrs)"]]
        row("Halted Batches", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def quality_flags(self) -> pd.DataFrame:
        section("PRODUCTION: Quality Flags (Defect Rate > 5%)")
        df  = self._data()
        out = df[df["Defect Rate %"] > 5][["Batch No","Product","Actual Qty","Defects","Defect Rate %","Shift"]]
        out = out.sort_values("Defect Rate %", ascending=False)
        row("High Defect Batches", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def target_vs_actual(self) -> pd.DataFrame:
        section("PRODUCTION: Target vs Actual Output")
        df  = self._data()
        out = df.groupby("Product").agg(
            Target=("Target Qty","sum"),
            Actual=("Actual Qty","sum"),
            Variance=("Actual Qty",lambda x: x.sum()-df.loc[x.index,"Target Qty"].sum())
        ).reset_index()
        out["Achievement%"] = (out["Actual"]/out["Target"].replace(0,np.nan)*100).round(2)
        print(out.to_string(index=False))
        return out

    def production_report(self):
        section("PRODUCTION: Export Full Report")
        save_excel({
            "Summary":       pd.DataFrame([self.batch_summary()]),
            "Efficiency":    pd.DataFrame([self.efficiency_analysis()]),
            "Defects":       pd.DataFrame([self.defect_analysis()]),
            "Downtime":      self.downtime_analysis(),
            "OEE":           pd.DataFrame([self.oee_report()]),
            "Shifts":        self.shift_performance(),
            "Halted":        self.halted_batches(),
            "Quality_Flags": self.quality_flags(),
            "Target_Actual": self.target_vs_actual(),
        }, f"Production_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.batch_summary()
        self.efficiency_analysis()
        self.defect_analysis()
        self.downtime_analysis()
        self.oee_report()
        self.shift_performance()
        self.halted_batches()
        self.quality_flags()
        self.target_vs_actual()
        self.production_report()


# ================================================================
# ROLE 8 - PROCUREMENT
# Methods: reorder_alert, generate_po, supplier_summary,
#          budget_vs_actual, critical_items, lead_time_analysis,
#          procurement_report
# ================================================================
class ProcurementRole:

    def _data(self) -> pd.DataFrame:
        df = load("Inventory")
        if df.empty: return df
        for col in ["Current Stock","Reorder Level","Unit Cost","Stock In","Stock Out"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        return df

    def reorder_alert(self) -> pd.DataFrame:
        section("PROCUREMENT: Reorder Alert")
        df  = self._data()
        out = df[df["Current Stock"] <= df["Reorder Level"]].copy()
        out["Order Qty"]   = (out["Reorder Level"] * 2) - out["Current Stock"]
        out["Order Value"] = out["Order Qty"] * out["Unit Cost"]
        out = out[["SKU","Item Name","Category","Current Stock","Reorder Level","Order Qty","Order Value"]]
        row("Items Requiring Reorder", len(out))
        row("Total Order Value",       f"Rs {out['Order Value'].sum():,.0f}")
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def generate_po(self) -> pd.DataFrame:
        section("PROCUREMENT: Generate Purchase Orders")
        df  = self._data()
        po  = df[df["Current Stock"] <= df["Reorder Level"]].copy()
        po["PO_Number"]   = [f"PO-{str(i+1001).zfill(4)}" for i in range(len(po))]
        po["Order Qty"]   = (po["Reorder Level"] * 2) - po["Current Stock"]
        po["Order Value"] = po["Order Qty"] * po["Unit Cost"]
        po["PO_Date"]     = TODAY.strftime("%d-%b-%Y")
        po["Status"]      = "Draft"
        out = po[["PO_Number","PO_Date","SKU","Item Name","Category","Order Qty","Unit Cost","Order Value","Status"]]
        row("Purchase Orders Generated", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def supplier_summary(self) -> pd.DataFrame:
        section("PROCUREMENT: Supplier / Category Summary")
        df  = self._data()
        out = df.groupby("Category").agg(
            Items=("SKU","count"),
            Total_Ordered=("Stock In","sum"),
            Avg_Unit_Cost=("Unit Cost","mean"),
            Total_Value=("Unit Cost",lambda x:(x * df.loc[x.index,"Stock In"]).sum())
        ).round(2).reset_index()
        print(out.to_string(index=False))
        return out

    def budget_vs_actual(self, monthly_budget=500000) -> dict:
        section("PROCUREMENT: Budget vs Actual Spend")
        df      = self._data()
        actual  = (df["Stock In"] * df["Unit Cost"]).sum()
        result  = {
            "budget":    monthly_budget,
            "actual":    actual,
            "variance":  monthly_budget - actual,
            "util_pct":  round(actual/monthly_budget*100, 2),
        }
        row("Monthly Budget",  f"Rs {result['budget']:,.0f}")
        row("Actual Spend",    f"Rs {result['actual']:,.0f}")
        row("Variance",        f"Rs {result['variance']:,.0f}")
        row("Budget Utilized", f"{result['util_pct']}%")
        return result

    def critical_items(self) -> pd.DataFrame:
        section("PROCUREMENT: Critical Items (OOS or Very Low)")
        df  = self._data()
        out = df[df["Current Stock"] <= df["Reorder Level"] * 0.5]
        out = out[["SKU","Item Name","Current Stock","Reorder Level","Unit Cost"]].sort_values("Current Stock")
        row("Critical Items", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def lead_time_analysis(self) -> pd.DataFrame:
        section("PROCUREMENT: Lead Time Estimation (by Category)")
        df  = self._data()
        df["Consumption_Rate"] = df["Stock Out"] / 30
        df["Days_Left"]        = np.where(df["Consumption_Rate"]>0,
            df["Current Stock"]/df["Consumption_Rate"], 999).round(1)
        out = df[["SKU","Item Name","Category","Current Stock","Consumption_Rate","Days_Left"]] \
                .sort_values("Days_Left")
        out = out[out["Days_Left"] < 30]
        row("Items Expiring in 30 days", len(out))
        if not out.empty:
            print(out.to_string(index=False))
        return out

    def procurement_report(self):
        section("PROCUREMENT: Export Full Report")
        save_excel({
            "Reorder_Alert":  self.reorder_alert(),
            "Purchase_Orders":self.generate_po(),
            "Supplier":       self.supplier_summary(),
            "Budget":         pd.DataFrame([self.budget_vs_actual()]),
            "Critical_Items": self.critical_items(),
            "Lead_Time":      self.lead_time_analysis(),
        }, f"Procurement_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.reorder_alert()
        self.generate_po()
        self.supplier_summary()
        self.budget_vs_actual()
        self.critical_items()
        self.lead_time_analysis()
        self.procurement_report()


# ================================================================
# ROLE 9 - MANAGEMENT
# Methods: business_health_score, executive_summary,
#          kpi_dashboard, department_scorecard,
#          risk_flags, mis_daily, mis_weekly, mis_monthly,
#          management_report
# ================================================================
class ManagementRole:

    def business_health_score(self) -> dict:
        section("MANAGEMENT: Business Health Score")
        sales  = SalesRole()
        svc    = ServiceRole()
        inv    = InventoryRole()
        prod   = ProductionRole()
        fin    = FinanceRole()
        hr     = HRRole()

        try:
            target_pct  = sales.target_achievement()["pct"]
            sla_pct     = svc.sla_compliance()["rate"]
            stock_adeq  = inv.stock_summary()["adequacy_pct"]
            avg_eff     = prod.efficiency_analysis()["avg_efficiency"]
            profit_margin = fin.pl_summary()["profit_margin"]
            attrition   = hr.headcount_summary()["attrition"]
        except Exception:
            target_pct = sla_pct = stock_adeq = avg_eff = profit_margin = 0
            attrition = 100

        sales_score   = min(target_pct / 100 * 25, 25)
        service_score = sla_pct / 100 * 20
        inv_score     = stock_adeq / 100 * 15
        prod_score    = min(avg_eff / 100 * 20, 20)
        fin_score     = min(profit_margin / 40 * 15, 15)
        hr_score      = max(0, (1 - attrition/100) * 5)
        total         = round(sales_score + service_score + inv_score + prod_score + fin_score + hr_score, 1)

        label = "EXCELLENT" if total>=80 else ("GOOD" if total>=60 else ("NEEDS IMPROVEMENT" if total>=40 else "CRITICAL"))

        section("MANAGEMENT: Business Health Score")
        row("Sales Score (25)",    round(sales_score, 1))
        row("Service Score (20)",  round(service_score, 1))
        row("Inventory Score (15)",round(inv_score, 1))
        row("Production Score (20)",round(prod_score,1))
        row("Finance Score (15)",  round(fin_score, 1))
        row("HR Score (5)",        round(hr_score, 1))
        row("TOTAL HEALTH SCORE",  f"{total}/100")
        row("STATUS",              label)
        return {"score": total, "label": label}

    def executive_summary(self) -> dict:
        section("MANAGEMENT: Executive Summary")
        data = load_all()
        summary = {}

        if not data["Sales"].empty:
            df = data["Sales"]
            df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
            summary["total_revenue"]  = df["Total"].sum()
            summary["sales_txns"]     = len(df)

        if not data["HR"].empty:
            df = data["HR"]
            summary["headcount"]     = len(df)
            summary["active_staff"]  = len(df[df["Status"]=="Active"]) if "Status" in df.columns else len(df)

        if not data["Finance"].empty:
            df = data["Finance"]
            df["Net Amount"] = pd.to_numeric(df["Net Amount"], errors="coerce").fillna(0)
            inc = df[df["Type"]=="Income"]["Net Amount"].sum() if "Type" in df.columns else 0
            exp = df[df["Type"]=="Expense"]["Net Amount"].sum() if "Type" in df.columns else 0
            summary["net_profit"]    = inc - exp
            summary["profit_margin"] = round((inc-exp)/max(inc,1)*100, 2)

        if not data["Service"].empty:
            df = data["Service"]
            summary["open_tickets"]   = len(df[df["Status"]=="Open"]) if "Status" in df.columns else 0
            summary["resolved_tickets"]= len(df[df["Status"]=="Resolved"]) if "Status" in df.columns else 0

        if not data["Inventory"].empty:
            df = data["Inventory"]
            df["Current Stock"] = pd.to_numeric(df["Current Stock"], errors="coerce").fillna(0)
            summary["oos_items"] = len(df[df["Current Stock"]==0])

        if not data["Production"].empty:
            df = data["Production"]
            df["Efficiency %"] = pd.to_numeric(df["Efficiency %"], errors="coerce").fillna(0)
            summary["avg_production_eff"] = round(df["Efficiency %"].mean(), 2)

        for k, v in summary.items():
            row(k.replace("_"," ").title(), f"Rs {v:,.0f}" if "revenue" in k or "profit" in k else v)
        return summary

    def kpi_dashboard(self) -> pd.DataFrame:
        section("MANAGEMENT: KPI Dashboard")
        kpis = []
        s  = SalesRole();  sv = ServiceRole()
        hr = HRRole();     fin = FinanceRole()
        inv = InventoryRole(); prod = ProductionRole()

        try:
            s_data  = s.mtd_report()
            kpis.append({"KPI":"MTD Revenue","Value":f"Rs {s_data['mtd_revenue']:,.0f}","Dept":"Sales"})
        except: pass
        try:
            sla = sv.sla_compliance()
            kpis.append({"KPI":"SLA Compliance","Value":f"{sla['rate']}%","Dept":"Service"})
            kpis.append({"KPI":"Open Tickets","Value":sv.ticket_summary()["open"],"Dept":"Service"})
        except: pass
        try:
            h = hr.headcount_summary()
            kpis.append({"KPI":"Active Employees","Value":h["active"],"Dept":"HR"})
            kpis.append({"KPI":"Attrition Rate","Value":f"{h['attrition']}%","Dept":"HR"})
        except: pass
        try:
            pl = fin.pl_summary()
            kpis.append({"KPI":"Net Profit","Value":f"Rs {pl['net_profit']:,.0f}","Dept":"Finance"})
            kpis.append({"KPI":"Profit Margin","Value":f"{pl['profit_margin']}%","Dept":"Finance"})
        except: pass
        try:
            i = inv.stock_summary()
            kpis.append({"KPI":"Stock Adequacy","Value":f"{i['adequacy_pct']}%","Dept":"Inventory"})
            kpis.append({"KPI":"Out of Stock","Value":i["out_of_stock"],"Dept":"Inventory"})
        except: pass
        try:
            p = prod.efficiency_analysis()
            kpis.append({"KPI":"Avg Efficiency","Value":f"{p['avg_efficiency']}%","Dept":"Production"})
        except: pass

        df_kpi = pd.DataFrame(kpis)
        print(df_kpi.to_string(index=False))
        return df_kpi

    def department_scorecard(self) -> pd.DataFrame:
        section("MANAGEMENT: Department Scorecard")
        scores = []
        metrics = [
            ("Sales",      lambda: min(SalesRole().target_achievement()["pct"],100)),
            ("Service",    lambda: ServiceRole().sla_compliance()["rate"]),
            ("HR",         lambda: max(0, 100-HRRole().headcount_summary()["attrition"]*10)),
            ("Finance",    lambda: min(FinanceRole().pl_summary()["profit_margin"]*2.5, 100)),
            ("Inventory",  lambda: InventoryRole().stock_summary()["adequacy_pct"]),
            ("Production", lambda: ProductionRole().efficiency_analysis()["avg_efficiency"]),
        ]
        for dept, fn in metrics:
            try:
                score = round(fn(), 1)
                grade = "A" if score>=90 else ("B" if score>=75 else ("C" if score>=60 else "D"))
                scores.append({"Department":dept, "Score":score, "Grade":grade})
                row(dept, f"{score} ({grade})")
            except Exception as e:
                scores.append({"Department":dept,"Score":"N/A","Grade":"N/A"})
        return pd.DataFrame(scores)

    def risk_flags(self) -> pd.DataFrame:
        section("MANAGEMENT: Risk Flags")
        flags = []
        try:
            inv = InventoryRole()
            oos = inv.stock_summary()["out_of_stock"]
            low = inv.stock_summary()["low_stock"]
            if oos > 0:  flags.append({"Risk":"Out of Stock Items","Count":oos,"Severity":"HIGH","Dept":"Inventory"})
            if low > 10: flags.append({"Risk":"High Low Stock Count","Count":low,"Severity":"MEDIUM","Dept":"Inventory"})
        except: pass
        try:
            svc = ServiceRole()
            esc = svc.ticket_summary()["escalated"]
            brch = svc.sla_compliance()["breached"]
            if esc > 0:  flags.append({"Risk":"Escalated Tickets","Count":esc,"Severity":"HIGH","Dept":"Service"})
            if brch > 5: flags.append({"Risk":"SLA Breaches","Count":brch,"Severity":"HIGH","Dept":"Service"})
        except: pass
        try:
            prod = ProductionRole()
            halt = prod.batch_summary()["halted"]
            if halt > 0: flags.append({"Risk":"Halted Batches","Count":halt,"Severity":"HIGH","Dept":"Production"})
        except: pass
        try:
            fin = FinanceRole()
            pend = len(fin.pending_approvals())
            if pend > 5: flags.append({"Risk":"High Pending Approvals","Count":pend,"Severity":"MEDIUM","Dept":"Finance"})
        except: pass
        try:
            hr = HRRole()
            low_leave = len(hr.low_leave_alerts())
            if low_leave > 3: flags.append({"Risk":"Low Leave Balance Staff","Count":low_leave,"Severity":"LOW","Dept":"HR"})
        except: pass

        df_flags = pd.DataFrame(flags) if flags else pd.DataFrame(columns=["Risk","Count","Severity","Dept"])
        row("Total Risk Flags", len(df_flags))
        if not df_flags.empty:
            print(df_flags.to_string(index=False))
        return df_flags

    def mis_daily(self):
        section("MANAGEMENT: Daily MIS Report")
        self.executive_summary()
        self.risk_flags()

    def mis_weekly(self):
        section("MANAGEMENT: Weekly MIS Report")
        SalesRole().revenue_trend()
        ServiceRole().tat_analysis()
        ProductionRole().shift_performance()
        InventoryRole().stock_valuation()

    def mis_monthly(self):
        section("MANAGEMENT: Monthly MIS Report")
        self.business_health_score()
        self.department_scorecard()
        self.kpi_dashboard()
        HRRole().monthly_hr_report()
        FinanceRole().finance_report()

    def management_report(self):
        section("MANAGEMENT: Export Full Management Report")
        save_excel({
            "Health_Score":   pd.DataFrame([self.business_health_score()]),
            "KPI_Dashboard":  self.kpi_dashboard(),
            "Scorecard":      self.department_scorecard(),
            "Risk_Flags":     self.risk_flags(),
            "Exec_Summary":   pd.DataFrame([self.executive_summary()]),
        }, f"Management_Report_{TODAY.strftime('%Y%m%d')}.xlsx")

    def run_all(self):
        self.executive_summary()
        self.kpi_dashboard()
        self.department_scorecard()
        self.risk_flags()
        self.business_health_score()
        self.management_report()


# ================================================================
# ENTRY POINT - Run by Role or Run All
# ================================================================
ROLES = {
    "admin":       AdminRole,
    "sales":       SalesRole,
    "hr":          HRRole,
    "finance":     FinanceRole,
    "inventory":   InventoryRole,
    "service":     ServiceRole,
    "production":  ProductionRole,
    "procurement": ProcurementRole,
    "management":  ManagementRole,
}

def run_role(role_name: str):
    cls = ROLES.get(role_name.lower())
    if not cls:
        print(f"Unknown role: {role_name}. Choose from: {list(ROLES.keys())}")
        return
    cls().run_all()

def run_all_roles():
    section("RUNNING ALL ROLES")
    for name, cls in ROLES.items():
        print(f"\n>>> Running: {name.upper()}")
        try:
            cls().run_all()
        except Exception as e:
            print(f"  [ERROR] {name}: {e}")

if __name__ == "__main__":
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else "all"
    if arg == "all":
        run_all_roles()
    elif arg in ROLES:
        run_role(arg)
    else:
        print(f"Usage: python master_automation.py [all | {'|'.join(ROLES.keys())}]")
