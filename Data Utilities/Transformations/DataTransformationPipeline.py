"""
Data Transformation Pipeline
Handles cleaning, validation, normalization, and enrichment for all departments
"""

import pandas as pd
import numpy as np
from datetime import datetime
import re
import warnings
warnings.filterwarnings("ignore")

# ── Cleaners ──────────────────────────────────────────────────
def clean_text_columns(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(r'\s+', ' ', regex=True)
    return df

def standardize_dates(df: pd.DataFrame, cols: list, fmt="%d-%b-%Y") -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime(fmt)
    return df

def normalize_case(df: pd.DataFrame, cols: list, mode="title") -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            if mode == "upper":   df[col] = df[col].str.upper()
            elif mode == "lower": df[col] = df[col].str.lower()
            else:                 df[col] = df[col].str.title()
    return df

def remove_duplicates(df: pd.DataFrame, subset: list = None) -> tuple[pd.DataFrame, int]:
    before = len(df)
    df = df.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
    return df, before - len(df)

def fill_nulls(df: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """rules = {col: strategy} where strategy: 'mean'|'median'|'mode'|<literal>"""
    for col, strategy in rules.items():
        if col not in df.columns:
            continue
        if strategy == "mean":   df[col] = df[col].fillna(df[col].mean())
        elif strategy == "median": df[col] = df[col].fillna(df[col].median())
        elif strategy == "mode": df[col] = df[col].fillna(df[col].mode()[0] if not df[col].mode().empty else "Unknown")
        else:                    df[col] = df[col].fillna(strategy)
    return df

def enforce_numeric(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df

def enforce_positive(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = df[col].clip(lower=0)
    return df

def validate_range(df: pd.DataFrame, col: str, min_val=None, max_val=None) -> pd.Series:
    """Returns boolean mask of valid rows"""
    mask = pd.Series([True] * len(df), index=df.index)
    if col in df.columns:
        if min_val is not None: mask &= df[col] >= min_val
        if max_val is not None: mask &= df[col] <= max_val
    return mask

def detect_outliers_zscore(df: pd.DataFrame, cols: list, threshold=3.0) -> pd.DataFrame:
    df = df.copy()
    for col in cols:
        if col not in df.columns:
            continue
        nums = pd.to_numeric(df[col], errors="coerce")
        mean, std = nums.mean(), nums.std()
        if std > 0:
            df[f"{col}_Outlier"] = ((nums - mean).abs() > threshold * std)
    return df

def detect_outliers_iqr(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    df = df.copy()
    for col in cols:
        if col not in df.columns:
            continue
        q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
        iqr = q3 - q1
        df[f"{col}_IQR_Outlier"] = (df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)
    return df

# ── Transformations ───────────────────────────────────────────
def add_date_features(df: pd.DataFrame, date_col: str) -> pd.DataFrame:
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df["Year"] = df[date_col].dt.year
    df["Month"] = df[date_col].dt.month
    df["Month_Name"] = df[date_col].dt.strftime("%B")
    df["Quarter"] = "Q" + df[date_col].dt.quarter.astype(str)
    df["Week_No"] = df[date_col].dt.isocalendar().week.astype(int)
    df["Day_Name"] = df[date_col].dt.day_name()
    df["Is_Weekend"] = df[date_col].dt.dayofweek >= 5
    return df

def pivot_summary(df: pd.DataFrame, index: str, values: str, aggfunc="sum") -> pd.DataFrame:
    return df.pivot_table(index=index, values=values, aggfunc=aggfunc).reset_index()

def calculate_growth(df: pd.DataFrame, value_col: str, period_col: str) -> pd.DataFrame:
    df = df.sort_values(period_col)
    df["Growth"] = df[value_col].pct_change() * 100
    df["Growth_Flag"] = df["Growth"].apply(
        lambda x: "📈 Growth" if x > 0 else ("📉 Decline" if x < 0 else "Stable")
    )
    return df

def bin_column(df: pd.DataFrame, col: str, bins: list, labels: list) -> pd.DataFrame:
    if col in df.columns:
        df[f"{col}_Band"] = pd.cut(df[col], bins=bins, labels=labels, include_lowest=True)
    return df

def flag_records(df: pd.DataFrame, conditions: dict) -> pd.DataFrame:
    """conditions = {flag_col_name: boolean_series}"""
    for name, cond in conditions.items():
        df[name] = cond
    return df

# ── Department Pipelines ──────────────────────────────────────
def transform_sales(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_text_columns(df, ["Rep Name", "Region", "Product", "Category"])
    df = normalize_case(df, ["Region", "Category"])
    df = enforce_numeric(df, ["Qty", "Unit Price", "Total"])
    df = enforce_positive(df, ["Qty", "Unit Price", "Total"])
    df = add_date_features(df, "Date") if "Date" in df.columns else df
    df = detect_outliers_zscore(df, ["Total"])
    df = bin_column(df, "Total", [0, 1000, 5000, 20000, np.inf], ["Small", "Medium", "Large", "Enterprise"])
    df, dupes = remove_duplicates(df)
    print(f"Sales: {len(df)} rows, {dupes} duplicates removed")
    return df

def transform_hr(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_text_columns(df, ["Name", "Department", "Designation"])
    df = normalize_case(df, ["Name", "Department", "Designation"])
    df = enforce_numeric(df, ["Salary", "Leave Balance"])
    df = enforce_positive(df, ["Salary", "Leave Balance"])
    df = standardize_dates(df, ["Join Date", "Appraisal Due"])
    df = fill_nulls(df, {"Salary": "median", "Leave Balance": 0, "Status": "Active"})
    df = detect_outliers_zscore(df, ["Salary"])
    df["Tenure_Days"] = (pd.Timestamp.today() - pd.to_datetime(df.get("Join Date"), errors="coerce")).dt.days
    df["Tenure_Years"] = (df["Tenure_Days"] / 365).round(1)
    df, dupes = remove_duplicates(df, subset=["Emp ID"])
    print(f"HR: {len(df)} rows, {dupes} duplicates removed")
    return df

def transform_finance(df: pd.DataFrame) -> pd.DataFrame:
    df = enforce_numeric(df, ["Amount", "Tax", "Net Amount"])
    df = enforce_positive(df, ["Amount"])
    df = add_date_features(df, "Date") if "Date" in df.columns else df
    df = fill_nulls(df, {"Status": "Pending", "Tax": 0})
    df = detect_outliers_iqr(df, ["Net Amount"])
    df, dupes = remove_duplicates(df, subset=["Voucher No"])
    print(f"Finance: {len(df)} rows, {dupes} duplicates removed")
    return df

def transform_inventory(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_text_columns(df, ["Item Name", "Category"])
    df = enforce_numeric(df, ["Stock In", "Stock Out", "Current Stock", "Reorder Level", "Unit Cost"])
    df = enforce_positive(df, ["Stock In", "Stock Out", "Current Stock", "Reorder Level", "Unit Cost"])
    df["Total Value"] = df["Current Stock"] * df["Unit Cost"]
    df["Stock Status"] = np.select(
        [df["Current Stock"] == 0, df["Current Stock"] <= df["Reorder Level"]],
        ["Out of Stock", "Low Stock"],
        default="In Stock"
    )
    df, dupes = remove_duplicates(df, subset=["SKU"])
    print(f"Inventory: {len(df)} rows, {dupes} duplicates removed")
    return df

def transform_service(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_text_columns(df, ["Customer", "Issue Type", "Priority", "Assigned To"])
    df = normalize_case(df, ["Priority", "Issue Type"])
    df = enforce_numeric(df, ["TAT (Days)", "Satisfaction"])
    df["SLA_Limit"] = df["Priority"].map({"Critical": 1, "High": 2, "Medium": 3, "Low": 5}).fillna(5)
    df["SLA_Breached"] = df["TAT (Days)"] > df["SLA_Limit"]
    df = add_date_features(df, "Date") if "Date" in df.columns else df
    print(f"Service: {len(df)} rows processed")
    return df

def transform_production(df: pd.DataFrame) -> pd.DataFrame:
    df = enforce_numeric(df, ["Target Qty", "Actual Qty", "Defects", "Efficiency %", "Downtime (Hrs)"])
    df = enforce_positive(df, ["Target Qty", "Actual Qty", "Defects", "Downtime (Hrs)"])
    df["Efficiency %"] = np.where(df["Target Qty"] > 0,
        (df["Actual Qty"] / df["Target Qty"] * 100).round(2), 0)
    df["Defect Rate %"] = np.where(df["Actual Qty"] > 0,
        (df["Defects"] / df["Actual Qty"] * 100).round(2), 0)
    df["Quality_Flag"] = np.where(df["Defect Rate %"] > 5, "[!] High Defects", "[OK]")
    df["Efficiency_Band"] = pd.cut(df["Efficiency %"],
        bins=[0, 70, 85, 95, 100], labels=["[Poor]", "[Below Target]", "[Good]", "[Excellent]"])
    print(f"Production: {len(df)} rows processed")
    return df

# ── Full Pipeline ─────────────────────────────────────────────
def run_full_pipeline(data_sources: dict) -> dict:
    pipelines = {
        "Sales": transform_sales,
        "HR": transform_hr,
        "Finance": transform_finance,
        "Inventory": transform_inventory,
        "Service": transform_service,
        "Production": transform_production,
    }
    results = {}
    for dept, df in data_sources.items():
        if dept in pipelines and not df.empty:
            try:
                results[dept] = pipelines[dept](df.copy())
            except Exception as e:
                print(f"Error transforming {dept}: {e}")
                results[dept] = df
    return results

# ── Data Profile ──────────────────────────────────────────────
def profile_dataframe(df: pd.DataFrame, name="DataFrame") -> pd.DataFrame:
    profile = []
    for col in df.columns:
        profile.append({
            "Column": col,
            "Type": str(df[col].dtype),
            "Non-Null": df[col].notna().sum(),
            "Null %": round(df[col].isna().mean() * 100, 2),
            "Unique": df[col].nunique(),
            "Min": df[col].min() if df[col].dtype in [np.float64, np.int64] else "",
            "Max": df[col].max() if df[col].dtype in [np.float64, np.int64] else "",
            "Mean": round(df[col].mean(), 2) if df[col].dtype in [np.float64, np.int64] else "",
        })
    result = pd.DataFrame(profile)
    print(f"\n=== Profile: {name} ({len(df)} rows) ===")
    print(result.to_string(index=False))
    return result
