"""
MIS Report Generator - Daily, Weekly, Monthly
Generates formatted reports from Excel/CSV data sources
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import os

# ── Config ────────────────────────────────────────────────────
DATA_DIR = Path("./data")
OUTPUT_DIR = Path("./reports")
OUTPUT_DIR.mkdir(exist_ok=True)

TODAY = datetime.today()
MONTH_START = TODAY.replace(day=1)
WEEK_START = TODAY - timedelta(days=TODAY.weekday())

DEPT_FILES = {
    "Sales": "sales_data.csv",
    "HR": "hr_data.csv",
    "Finance": "finance_data.csv",
    "Inventory": "inventory_data.csv",
    "Service": "service_data.csv",
    "Production": "production_data.csv",
}

# ── Loaders ───────────────────────────────────────────────────
def load(dept: str) -> pd.DataFrame:
    path = DATA_DIR / DEPT_FILES.get(dept, "")
    if path.exists():
        df = pd.read_csv(path, parse_dates=True)
        df.columns = df.columns.str.strip()
        return df
    return pd.DataFrame()

# ── Sales KPIs ────────────────────────────────────────────────
def sales_kpis(period="daily") -> dict:
    df = load("Sales")
    if df.empty:
        return {}
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)

    if period == "daily":
        mask = df["Date"].dt.date == TODAY.date()
    elif period == "weekly":
        mask = df["Date"] >= WEEK_START
    else:  # monthly
        mask = df["Date"] >= MONTH_START

    filtered = df[mask]
    return {
        "period": period,
        "total_revenue": filtered["Total"].sum(),
        "transactions": len(filtered),
        "avg_order": filtered["Total"].mean() if len(filtered) else 0,
        "by_region": filtered.groupby("Region")["Total"].sum().to_dict() if "Region" in filtered.columns else {},
        "by_rep": filtered.groupby("Rep Name")["Total"].sum().sort_values(ascending=False).head(5).to_dict() if "Rep Name" in filtered.columns else {},
        "by_category": filtered.groupby("Category")["Total"].sum().to_dict() if "Category" in filtered.columns else {},
    }

# ── HR KPIs ───────────────────────────────────────────────────
def hr_kpis() -> dict:
    df = load("HR")
    if df.empty:
        return {}
    df["Salary"] = pd.to_numeric(df.get("Salary", 0), errors="coerce").fillna(0)
    df["Leave Balance"] = pd.to_numeric(df.get("Leave Balance", 0), errors="coerce").fillna(0)

    active = df[df.get("Status", pd.Series()) == "Active"] if "Status" in df.columns else df
    return {
        "total_employees": len(df),
        "active": len(active),
        "attrition_rate": round((len(df) - len(active)) / max(len(df), 1) * 100, 2),
        "avg_salary": round(active["Salary"].mean(), 2),
        "total_payroll": active["Salary"].sum(),
        "low_leave": len(active[active["Leave Balance"] < 3]),
        "by_dept": df.groupby("Department").size().to_dict() if "Department" in df.columns else {},
    }

# ── Finance KPIs ──────────────────────────────────────────────
def finance_kpis(period="daily") -> dict:
    df = load("Finance")
    if df.empty:
        return {}
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Net Amount"] = pd.to_numeric(df.get("Net Amount", 0), errors="coerce").fillna(0)

    mask = (df["Date"] >= MONTH_START) if period == "monthly" else (df["Date"].dt.date == TODAY.date())
    filtered = df[mask] if "Date" in df.columns else df

    income = filtered[filtered.get("Type", pd.Series()) == "Income"]["Net Amount"].sum() if "Type" in filtered.columns else 0
    expense = filtered[filtered.get("Type", pd.Series()) == "Expense"]["Net Amount"].sum() if "Type" in filtered.columns else 0
    return {
        "income": income,
        "expense": expense,
        "net_profit": income - expense,
        "profit_margin": round((income - expense) / max(income, 1) * 100, 2),
        "pending_approvals": len(filtered[filtered.get("Status", pd.Series()) == "Pending"]) if "Status" in filtered.columns else 0,
    }

# ── Inventory KPIs ────────────────────────────────────────────
def inventory_kpis() -> dict:
    df = load("Inventory")
    if df.empty:
        return {}
    df["Current Stock"] = pd.to_numeric(df.get("Current Stock", 0), errors="coerce").fillna(0)
    df["Reorder Level"] = pd.to_numeric(df.get("Reorder Level", 0), errors="coerce").fillna(0)
    df["Unit Cost"] = pd.to_numeric(df.get("Unit Cost", 0), errors="coerce").fillna(0)

    low = df[df["Current Stock"] <= df["Reorder Level"]]
    out = df[df["Current Stock"] == 0]
    return {
        "total_skus": len(df),
        "low_stock": len(low),
        "out_of_stock": len(out),
        "total_value": (df["Current Stock"] * df["Unit Cost"]).sum(),
        "stock_adequacy": round((len(df) - len(out)) / max(len(df), 1) * 100, 2),
        "critical_items": low["Item Name"].tolist() if "Item Name" in low.columns else [],
    }

# ── Service KPIs ──────────────────────────────────────────────
def service_kpis() -> dict:
    df = load("Service")
    if df.empty:
        return {}
    df["TAT (Days)"] = pd.to_numeric(df.get("TAT (Days)", 0), errors="coerce").fillna(0)
    df["Satisfaction"] = pd.to_numeric(df.get("Satisfaction", 0), errors="coerce").fillna(0)
    status = df.get("Status", pd.Series(dtype=str))
    return {
        "total_tickets": len(df),
        "open": len(df[status == "Open"]),
        "resolved": len(df[status == "Resolved"]),
        "escalated": len(df[status == "Escalated"]),
        "resolution_rate": round(len(df[status == "Resolved"]) / max(len(df), 1) * 100, 2),
        "avg_tat": round(df["TAT (Days)"].mean(), 2),
        "csat_score": round(df["Satisfaction"].mean(), 2),
    }

# ── Production KPIs ───────────────────────────────────────────
def production_kpis() -> dict:
    df = load("Production")
    if df.empty:
        return {}
    for col in ["Efficiency %", "Defects", "Downtime (Hrs)", "Actual Qty", "Target Qty"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return {
        "avg_efficiency": round(df.get("Efficiency %", pd.Series([0])).mean(), 2),
        "total_defects": int(df.get("Defects", pd.Series([0])).sum()),
        "defect_rate": round(df.get("Defects", pd.Series([0])).sum() / max(df.get("Actual Qty", pd.Series([1])).sum(), 1) * 100, 2),
        "total_downtime": round(df.get("Downtime (Hrs)", pd.Series([0])).sum(), 2),
        "completed": len(df[df.get("Status", pd.Series()) == "Completed"]) if "Status" in df.columns else 0,
        "halted": len(df[df.get("Status", pd.Series()) == "Halted"]) if "Status" in df.columns else 0,
    }

# ── Report Builder ────────────────────────────────────────────
def build_report(period="daily") -> dict:
    return {
        "generated_at": TODAY.strftime("%Y-%m-%d %H:%M"),
        "period": period,
        "sales": sales_kpis(period),
        "hr": hr_kpis(),
        "finance": finance_kpis(period),
        "inventory": inventory_kpis(),
        "service": service_kpis(),
        "production": production_kpis(),
    }

def export_to_excel(report: dict, filename: str):
    writer = pd.ExcelWriter(OUTPUT_DIR / filename, engine="openpyxl")
    written = 0
    for dept, data in report.items():
        if not isinstance(data, dict) or not data:
            continue
        flat = {str(k): [v] if not isinstance(v, dict) else [str(v)] for k, v in data.items()}
        pd.DataFrame(flat).T.rename(columns={0: "Value"}).to_excel(writer, sheet_name=dept[:31])
        written += 1
    # Always write at least one sheet so the workbook is valid
    if written == 0:
        pd.DataFrame([["No data files found in ./data/ folder"]],
                     columns=["Message"]).to_excel(writer, sheet_name="Info", index=False)
    writer.close()
    print(f"Report exported: {OUTPUT_DIR / filename}")

def generate_daily_mis():
    report = build_report("daily")
    filename = f"MIS_Daily_{TODAY.strftime('%Y%m%d')}.xlsx"
    export_to_excel(report, filename)
    return report

def generate_weekly_mis():
    report = build_report("weekly")
    filename = f"MIS_Weekly_W{TODAY.strftime('%V_%Y')}.xlsx"
    export_to_excel(report, filename)
    return report

def generate_monthly_mis():
    report = build_report("monthly")
    filename = f"MIS_Monthly_{TODAY.strftime('%B_%Y')}.xlsx"
    export_to_excel(report, filename)
    return report

# ── Data Quality ──────────────────────────────────────────────
def run_data_quality_check() -> pd.DataFrame:
    results = []
    for dept, filename in DEPT_FILES.items():
        path = DATA_DIR / filename
        if not path.exists():
            results.append({"Department": dept, "Status": "File Missing", "Issues": "-"})
            continue
        df = pd.read_csv(path)
        issues = []
        null_pct = (df.isnull().sum() / len(df) * 100).max()
        dupe_count = df.duplicated().sum()
        if null_pct > 5: issues.append(f"Nulls: {null_pct:.1f}%")
        if dupe_count > 0: issues.append(f"Duplicates: {dupe_count}")
        results.append({
            "Department": dept,
            "Rows": len(df),
            "Columns": len(df.columns),
            "Status": "[!] Issues" if issues else "[OK] Clean",
            "Issues": "; ".join(issues) if issues else "None"
        })
    return pd.DataFrame(results)

# ── Entry Point ───────────────────────────────────────────────
if __name__ == "__main__":
    print("=== Generating MIS Reports ===")
    generate_daily_mis()
    generate_weekly_mis()
    generate_monthly_mis()
    print("\n=== Data Quality Check ===")
    print(run_data_quality_check().to_string(index=False))
