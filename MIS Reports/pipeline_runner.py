"""
Pipeline Runner - Loads, transforms, profiles, and exports all department data
"""

import sys
import os
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")

# ── Path Setup ────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_DIR   = os.path.join(BASE_DIR, "data")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
PIPE_DIR   = os.path.join(BASE_DIR, "..", "Data Utilities", "Transformations")

sys.path.insert(0, PIPE_DIR)
os.makedirs(REPORT_DIR, exist_ok=True)

# ── Import Pipeline ───────────────────────────────────────────
from DataTransformationPipeline import (
    run_full_pipeline,
    profile_dataframe,
    detect_outliers_zscore,
    detect_outliers_iqr,
)

# ── Load CSVs ─────────────────────────────────────────────────
FILES = {
    "Sales":      "sales_data.csv",
    "HR":         "hr_data.csv",
    "Finance":    "finance_data.csv",
    "Inventory":  "inventory_data.csv",
    "Service":    "service_data.csv",
    "Production": "production_data.csv",
}

print("=" * 55)
print("  DATA TRANSFORMATION PIPELINE")
print("=" * 55)

data = {}
for dept, fname in FILES.items():
    path = os.path.join(DATA_DIR, fname)
    if os.path.exists(path):
        data[dept] = pd.read_csv(path)
        print(f"[LOADED]  {dept:12s} -> {len(data[dept])} rows, {len(data[dept].columns)} cols")
    else:
        print(f"[MISSING] {dept:12s} -> {path}")

print()

# ── Run Pipeline ──────────────────────────────────────────────
print("Running transformations...")
print("-" * 55)
cleaned = run_full_pipeline(data)
print()

# ── Export Cleaned Data ───────────────────────────────────────
out_path = os.path.join(REPORT_DIR, "Cleaned_AllDepartments.xlsx")
writer = pd.ExcelWriter(out_path, engine="openpyxl")
for dept, df in cleaned.items():
    df.to_excel(writer, sheet_name=dept[:31], index=False)
writer.close()
print(f"[EXPORTED] Cleaned data -> reports/Cleaned_AllDepartments.xlsx")
print()

# ── Data Profiles ─────────────────────────────────────────────
print("=" * 55)
print("  DATA PROFILES")
print("=" * 55)
for dept, df in cleaned.items():
    profile_dataframe(df, dept)

# ── Outlier Summary ───────────────────────────────────────────
print()
print("=" * 55)
print("  OUTLIER DETECTION SUMMARY")
print("=" * 55)

outlier_config = {
    "Sales":      ["Total", "Qty", "Unit Price"],
    "HR":         ["Salary", "Leave Balance"],
    "Finance":    ["Net Amount", "Amount"],
    "Inventory":  ["Current Stock", "Unit Cost", "Total Value"],
    "Production": ["Efficiency %", "Defects", "Downtime (Hrs)"],
}

for dept, cols in outlier_config.items():
    if dept not in cleaned:
        continue
    df = cleaned[dept].copy()
    df = detect_outliers_zscore(df, cols)
    df = detect_outliers_iqr(df, cols)
    flag_cols = [c for c in df.columns if c.endswith("_Outlier") or c.endswith("_IQR_Outlier")]
    total_outliers = sum(df[c].sum() for c in flag_cols if df[c].dtype == bool)
    print(f"  {dept:12s}: {int(total_outliers)} outlier(s) flagged across {cols}")

# ── Department Summaries ──────────────────────────────────────
print()
print("=" * 55)
print("  DEPARTMENT KPI SUMMARIES")
print("=" * 55)

if "Sales" in cleaned:
    s = cleaned["Sales"]
    s["Total"] = pd.to_numeric(s["Total"], errors="coerce")
    print(f"\n  SALES")
    print(f"    Total Revenue   : Rs {s['Total'].sum():,.0f}")
    print(f"    Transactions    : {len(s)}")
    print(f"    Avg Order Value : Rs {s['Total'].mean():,.0f}")
    print(f"    Top Region      : {s.groupby('Region')['Total'].sum().idxmax()}")
    print(f"    Top Rep         : {s.groupby('Rep Name')['Total'].sum().idxmax()}")
    if "Total_Band" in s.columns:
        print(f"    Revenue Bands   : {s['Total_Band'].value_counts().to_dict()}")

if "HR" in cleaned:
    h = cleaned["HR"]
    h["Salary"] = pd.to_numeric(h["Salary"], errors="coerce")
    active = h[h["Status"] == "Active"] if "Status" in h.columns else h
    print(f"\n  HR")
    print(f"    Total Employees : {len(h)}")
    print(f"    Active          : {len(active)}")
    print(f"    Attrition Rate  : {round((len(h)-len(active))/max(len(h),1)*100,1)}%")
    print(f"    Avg Salary      : Rs {active['Salary'].mean():,.0f}")
    print(f"    Total Payroll   : Rs {active['Salary'].sum():,.0f}")
    if "Department" in h.columns:
        print(f"    Dept Headcount  : {h.groupby('Department').size().to_dict()}")

if "Finance" in cleaned:
    f = cleaned["Finance"]
    f["Net Amount"] = pd.to_numeric(f["Net Amount"], errors="coerce")
    inc  = f[f["Type"] == "Income"]["Net Amount"].sum() if "Type" in f.columns else 0
    exp  = f[f["Type"] == "Expense"]["Net Amount"].sum() if "Type" in f.columns else 0
    pend = len(f[f["Status"] == "Pending"]) if "Status" in f.columns else 0
    print(f"\n  FINANCE")
    print(f"    Total Income    : Rs {inc:,.0f}")
    print(f"    Total Expense   : Rs {exp:,.0f}")
    print(f"    Net Profit      : Rs {inc-exp:,.0f}")
    print(f"    Profit Margin   : {round((inc-exp)/max(inc,1)*100,1)}%")
    print(f"    Pending Apprvls : {pend}")

if "Inventory" in cleaned:
    i = cleaned["Inventory"]
    i["Current Stock"] = pd.to_numeric(i["Current Stock"], errors="coerce")
    i["Unit Cost"]     = pd.to_numeric(i["Unit Cost"], errors="coerce")
    i["Total Value"]   = i["Current Stock"] * i["Unit Cost"]
    low = len(i[i["Stock Status"] == "Low Stock"]) if "Stock Status" in i.columns else 0
    oos = len(i[i["Stock Status"] == "Out of Stock"]) if "Stock Status" in i.columns else 0
    print(f"\n  INVENTORY")
    print(f"    Total SKUs      : {len(i)}")
    print(f"    Stock Value     : Rs {i['Total Value'].sum():,.0f}")
    print(f"    Low Stock Items : {low}")
    print(f"    Out of Stock    : {oos}")
    print(f"    Stock Adequacy  : {round((len(i)-oos)/max(len(i),1)*100,1)}%")

if "Service" in cleaned:
    sv = cleaned["Service"]
    sv["TAT (Days)"]  = pd.to_numeric(sv["TAT (Days)"],  errors="coerce")
    sv["Satisfaction"] = pd.to_numeric(sv["Satisfaction"], errors="coerce")
    status = sv["Status"] if "Status" in sv.columns else pd.Series(dtype=str)
    print(f"\n  SERVICE")
    print(f"    Total Tickets   : {len(sv)}")
    print(f"    Open            : {len(sv[status == 'Open'])}")
    print(f"    Resolved        : {len(sv[status == 'Resolved'])}")
    print(f"    Escalated       : {len(sv[status == 'Escalated'])}")
    print(f"    Resolution Rate : {round(len(sv[status=='Resolved'])/max(len(sv),1)*100,1)}%")
    print(f"    Avg TAT Days    : {round(sv['TAT (Days)'].mean(),1)}")
    print(f"    CSAT Score      : {round(sv['Satisfaction'].mean(),2)}/5")
    if "SLA_Breached" in sv.columns:
        print(f"    SLA Breaches    : {sv['SLA_Breached'].sum()}")

if "Production" in cleaned:
    p = cleaned["Production"]
    for col in ["Efficiency %", "Defects", "Downtime (Hrs)", "Actual Qty", "Target Qty"]:
        if col in p.columns:
            p[col] = pd.to_numeric(p[col], errors="coerce")
    defect_rate = round(p["Defects"].sum() / max(p["Actual Qty"].sum(), 1) * 100, 2)
    oee = round(p["Efficiency %"].mean() * (1 - defect_rate / 100), 1)
    status = p["Status"] if "Status" in p.columns else pd.Series(dtype=str)
    print(f"\n  PRODUCTION")
    print(f"    Total Batches   : {len(p)}")
    print(f"    Avg Efficiency  : {round(p['Efficiency %'].mean(),1)}%")
    print(f"    Total Defects   : {int(p['Defects'].sum())}")
    print(f"    Defect Rate     : {defect_rate}%")
    print(f"    OEE             : {oee}%")
    print(f"    Total Downtime  : {round(p['Downtime (Hrs)'].sum(),1)} hrs")
    print(f"    Completed       : {len(p[status == 'Completed'])}")
    print(f"    Halted          : {len(p[status == 'Halted'])}")
    if "Efficiency_Band" in p.columns:
        print(f"    Efficiency Bands: {p['Efficiency_Band'].value_counts().to_dict()}")

print()
print("=" * 55)
print("  PIPELINE COMPLETE")
print(f"  Output: reports/Cleaned_AllDepartments.xlsx")
print("=" * 55)
