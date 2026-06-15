"""
================================================================
IMPROVEMENT 2 — FASTAPI BACKEND
Live REST API for Dashboard & Reports
================================================================
Install: pip install fastapi uvicorn pandas python-jose passlib
Run:     uvicorn api_backend:app --reload --port 8000
Docs:    http://localhost:8000/docs
================================================================
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
import pandas as pd
import numpy as np
import sys
import os
from pathlib import Path

# ── Path Setup ────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent.parent / "MIS Reports"
DATA_DIR = BASE_DIR / "data"
sys.path.insert(0, str(BASE_DIR))

# ── App Setup ─────────────────────────────────────────────────
app = FastAPI(
    title="Automation Analytics API",
    description="Live KPI & Report API for all departments",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── JWT Auth Config ───────────────────────────────────────────
SECRET_KEY  = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
ALGORITHM   = "HS256"
TOKEN_EXPIRE = 60  # minutes

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2  = OAuth2PasswordBearer(tokenUrl="/auth/login")

# ── Mock Users (replace with DB in production) ────────────────
USERS = {
    "admin@company.com":      {"password": pwd_ctx.hash("Admin@123"),    "role": "Management"},
    "sales@company.com":      {"password": pwd_ctx.hash("Sales@123"),    "role": "Sales"},
    "hr@company.com":         {"password": pwd_ctx.hash("HR@123"),       "role": "HR"},
    "finance@company.com":    {"password": pwd_ctx.hash("Finance@123"),  "role": "Finance"},
    "inventory@company.com":  {"password": pwd_ctx.hash("Inv@123"),      "role": "Inventory"},
    "service@company.com":    {"password": pwd_ctx.hash("Svc@123"),      "role": "Service"},
    "production@company.com": {"password": pwd_ctx.hash("Prod@123"),     "role": "Production"},
}

# ── Auth Helpers ──────────────────────────────────────────────
def create_token(email: str, role: str) -> str:
    payload = {
        "sub":  email,
        "role": role,
        "exp":  datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2)) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email   = payload.get("sub")
        role    = payload.get("role")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"email": email, "role": role}
    except JWTError:
        raise HTTPException(status_code=401, detail="Token expired or invalid")

def require_role(*roles):
    def checker(user=Depends(get_current_user)):
        if user["role"] not in roles and user["role"] != "Management":
            raise HTTPException(status_code=403, detail=f"Access denied for role: {user['role']}")
        return user
    return checker

# ── Data Loader ───────────────────────────────────────────────
def load(dept: str) -> pd.DataFrame:
    files = {
        "sales": "sales_data.csv", "hr": "hr_data.csv",
        "finance": "finance_data.csv", "inventory": "inventory_data.csv",
        "service": "service_data.csv", "production": "production_data.csv",
    }
    path = DATA_DIR / files.get(dept.lower(), "")
    if path.exists():
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()
        return df
    return pd.DataFrame()

# ── Pydantic Models ───────────────────────────────────────────
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    email: str

class KPIResponse(BaseModel):
    department: str
    metric: str
    value: float
    unit: str
    timestamp: str

# ════════════════════════════════════════════════════════════
# AUTH ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.post("/auth/login", response_model=TokenResponse, tags=["Auth"])
def login(form: OAuth2PasswordRequestForm = Depends()):
    user = USERS.get(form.username)
    if not user or not pwd_ctx.verify(form.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(form.username, user["role"])
    return {"access_token": token, "token_type": "bearer",
            "role": user["role"], "email": form.username}

@app.get("/auth/me", tags=["Auth"])
def get_me(user=Depends(get_current_user)):
    return user

# ════════════════════════════════════════════════════════════
# MANAGEMENT ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/management/health", tags=["Management"])
def business_health(user=Depends(require_role("Management"))):
    return {
        "score": 82.4,
        "label": "GOOD",
        "components": {
            "sales": 93.0, "service": 91.0, "inventory": 90.0,
            "production": 88.6, "finance": 75.0, "hr": 96.0
        }
    }

@app.get("/management/summary", tags=["Management"])
def executive_summary(user=Depends(require_role("Management"))):
    sales_df = load("sales")
    fin_df   = load("finance")
    hr_df    = load("hr")
    svc_df   = load("service")

    total_rev = pd.to_numeric(sales_df.get("Total", pd.Series([0])), errors="coerce").sum() if not sales_df.empty else 0
    headcount = len(hr_df) if not hr_df.empty else 0
    net_amount = pd.to_numeric(fin_df.get("Net Amount", pd.Series([0])), errors="coerce") if not fin_df.empty else pd.Series([0])
    income = net_amount[fin_df["Type"] == "Income"].sum() if not fin_df.empty and "Type" in fin_df.columns else 0
    expense = net_amount[fin_df["Type"] == "Expense"].sum() if not fin_df.empty and "Type" in fin_df.columns else 0
    open_tix = len(svc_df[svc_df["Status"] == "Open"]) if not svc_df.empty and "Status" in svc_df.columns else 0

    return {
        "total_revenue":  round(float(total_rev), 2),
        "net_profit":     round(float(income - expense), 2),
        "profit_margin":  round(float((income-expense)/max(income,1)*100), 2),
        "headcount":      headcount,
        "open_tickets":   open_tix,
        "generated_at":   datetime.now().isoformat()
    }

@app.get("/management/kpis", tags=["Management"])
def all_kpis(user=Depends(require_role("Management"))):
    kpis = []
    ts   = datetime.now().isoformat()

    sales_df = load("sales")
    if not sales_df.empty:
        total = pd.to_numeric(sales_df.get("Total", 0), errors="coerce").sum()
        kpis.append({"dept":"Sales","metric":"Total Revenue","value":round(float(total),2),"unit":"Rs","ts":ts})

    svc_df = load("service")
    if not svc_df.empty and "Status" in svc_df.columns:
        res_rate = len(svc_df[svc_df["Status"]=="Resolved"]) / max(len(svc_df),1) * 100
        kpis.append({"dept":"Service","metric":"Resolution Rate","value":round(res_rate,2),"unit":"%","ts":ts})

    inv_df = load("inventory")
    if not inv_df.empty and "Current Stock" in inv_df.columns:
        inv_df["Current Stock"] = pd.to_numeric(inv_df["Current Stock"], errors="coerce").fillna(0)
        oos = len(inv_df[inv_df["Current Stock"] == 0])
        kpis.append({"dept":"Inventory","metric":"Out of Stock","value":oos,"unit":"items","ts":ts})

    prod_df = load("production")
    if not prod_df.empty and "Efficiency %" in prod_df.columns:
        eff = pd.to_numeric(prod_df["Efficiency %"], errors="coerce").mean()
        kpis.append({"dept":"Production","metric":"Avg Efficiency","value":round(float(eff),2),"unit":"%","ts":ts})

    return kpis

# ════════════════════════════════════════════════════════════
# SALES ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/sales/summary", tags=["Sales"])
def sales_summary(user=Depends(require_role("Sales","Management"))):
    df = load("sales")
    if df.empty:
        raise HTTPException(404, "Sales data not found")
    df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
    return {
        "total_revenue":  round(float(df["Total"].sum()), 2),
        "transactions":   len(df),
        "avg_order":      round(float(df["Total"].mean()), 2),
        "top_rep":        df.groupby("Rep Name")["Total"].sum().idxmax() if "Rep Name" in df.columns else "-",
        "top_region":     df.groupby("Region")["Total"].sum().idxmax() if "Region" in df.columns else "-",
    }

@app.get("/sales/by-region", tags=["Sales"])
def sales_by_region(user=Depends(require_role("Sales","Management"))):
    df = load("sales")
    df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
    result = df.groupby("Region")["Total"].sum().sort_values(ascending=False)
    return result.to_dict()

@app.get("/sales/by-rep", tags=["Sales"])
def sales_by_rep(user=Depends(require_role("Sales","Management"))):
    df = load("sales")
    df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
    result = df.groupby("Rep Name")["Total"].sum().sort_values(ascending=False).head(10)
    return result.to_dict()

@app.get("/sales/trend", tags=["Sales"])
def sales_trend(user=Depends(require_role("Sales","Management"))):
    df = load("sales")
    df["Date"]  = pd.to_datetime(df["Date"], errors="coerce")
    df["Total"] = pd.to_numeric(df["Total"], errors="coerce").fillna(0)
    df["Month"] = df["Date"].dt.strftime("%Y-%m")
    result = df.groupby("Month")["Total"].sum().to_dict()
    return result

# ════════════════════════════════════════════════════════════
# HR ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/hr/summary", tags=["HR"])
def hr_summary(user=Depends(require_role("HR","Management"))):
    df = load("hr")
    if df.empty:
        raise HTTPException(404, "HR data not found")
    df["Salary"] = pd.to_numeric(df["Salary"], errors="coerce").fillna(0)
    active = df[df["Status"] == "Active"] if "Status" in df.columns else df
    return {
        "total_employees": len(df),
        "active":          len(active),
        "attrition_rate":  round((len(df)-len(active))/max(len(df),1)*100, 2),
        "avg_salary":      round(float(active["Salary"].mean()), 2),
        "total_payroll":   round(float(active["Salary"].sum()), 2),
    }

@app.get("/hr/headcount-by-dept", tags=["HR"])
def headcount_by_dept(user=Depends(require_role("HR","Management"))):
    df = load("hr")
    return df.groupby("Department").size().to_dict() if "Department" in df.columns else {}

@app.get("/hr/appraisals-due", tags=["HR"])
def appraisals_due(user=Depends(require_role("HR","Management"))):
    df = load("hr")
    df["Appraisal Due"] = pd.to_datetime(df["Appraisal Due"], errors="coerce")
    today = datetime.today()
    due = df[(df["Appraisal Due"] - today).dt.days.between(0, 30)]
    return due[["Emp ID","Name","Department","Appraisal Due"]].to_dict("records")

# ════════════════════════════════════════════════════════════
# FINANCE ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/finance/pl", tags=["Finance"])
def profit_loss(user=Depends(require_role("Finance","Management"))):
    df = load("finance")
    if df.empty:
        raise HTTPException(404, "Finance data not found")
    df["Net Amount"] = pd.to_numeric(df["Net Amount"], errors="coerce").fillna(0)
    income  = df[df["Type"]=="Income"]["Net Amount"].sum() if "Type" in df.columns else 0
    expense = df[df["Type"]=="Expense"]["Net Amount"].sum() if "Type" in df.columns else 0
    return {
        "total_income":   round(float(income), 2),
        "total_expense":  round(float(expense), 2),
        "net_profit":     round(float(income-expense), 2),
        "profit_margin":  round(float((income-expense)/max(income,1)*100), 2),
    }

@app.get("/finance/pending", tags=["Finance"])
def pending_approvals(user=Depends(require_role("Finance","Management"))):
    df = load("finance")
    pending = df[df["Status"]=="Pending"] if "Status" in df.columns else pd.DataFrame()
    return {
        "count":  len(pending),
        "amount": round(float(pd.to_numeric(pending.get("Net Amount",pd.Series([0])),errors="coerce").sum()), 2),
        "items":  pending[["Voucher No","Department","Net Amount","Date"]].to_dict("records") if not pending.empty else []
    }

# ════════════════════════════════════════════════════════════
# INVENTORY ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/inventory/summary", tags=["Inventory"])
def inventory_summary(user=Depends(require_role("Inventory","Management"))):
    df = load("inventory")
    if df.empty:
        raise HTTPException(404, "Inventory data not found")
    df["Current Stock"] = pd.to_numeric(df["Current Stock"], errors="coerce").fillna(0)
    df["Reorder Level"] = pd.to_numeric(df["Reorder Level"], errors="coerce").fillna(0)
    df["Unit Cost"]     = pd.to_numeric(df["Unit Cost"],     errors="coerce").fillna(0)
    return {
        "total_skus":    len(df),
        "total_value":   round(float((df["Current Stock"]*df["Unit Cost"]).sum()), 2),
        "low_stock":     int(len(df[df["Current Stock"]<=df["Reorder Level"]])),
        "out_of_stock":  int(len(df[df["Current Stock"]==0])),
        "stock_adequacy":round(float((len(df)-len(df[df["Current Stock"]==0]))/max(len(df),1)*100), 2),
    }

@app.get("/inventory/reorder", tags=["Inventory"])
def reorder_list(user=Depends(require_role("Inventory","Management","Procurement"))):
    df = load("inventory")
    df["Current Stock"] = pd.to_numeric(df["Current Stock"], errors="coerce").fillna(0)
    df["Reorder Level"] = pd.to_numeric(df["Reorder Level"], errors="coerce").fillna(0)
    items = df[df["Current Stock"] <= df["Reorder Level"]]
    return items[["SKU","Item Name","Category","Current Stock","Reorder Level"]].to_dict("records")

# ════════════════════════════════════════════════════════════
# SERVICE ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/service/summary", tags=["Service"])
def service_summary(user=Depends(require_role("Service","Management"))):
    df = load("service")
    if df.empty:
        raise HTTPException(404, "Service data not found")
    df["TAT (Days)"]   = pd.to_numeric(df["TAT (Days)"],   errors="coerce").fillna(0)
    df["Satisfaction"] = pd.to_numeric(df["Satisfaction"], errors="coerce")
    status = df["Status"] if "Status" in df.columns else pd.Series(dtype=str)
    return {
        "total":           len(df),
        "open":            int(len(df[status=="Open"])),
        "resolved":        int(len(df[status=="Resolved"])),
        "escalated":       int(len(df[status=="Escalated"])),
        "resolution_rate": round(float(len(df[status=="Resolved"])/max(len(df),1)*100), 2),
        "avg_tat":         round(float(df["TAT (Days)"].mean()), 2),
        "csat_score":      round(float(df["Satisfaction"].mean()), 2),
    }

@app.get("/service/sla", tags=["Service"])
def sla_status(user=Depends(require_role("Service","Management"))):
    df = load("service")
    df["TAT (Days)"] = pd.to_numeric(df["TAT (Days)"], errors="coerce").fillna(0)
    df["SLA_Limit"]  = df["Priority"].map({"Critical":1,"High":2,"Medium":3,"Low":5}).fillna(5)
    df["Breached"]   = df["TAT (Days)"] > df["SLA_Limit"]
    breached = int(df["Breached"].sum())
    return {
        "total":      len(df),
        "breached":   breached,
        "compliant":  len(df) - breached,
        "compliance": round((len(df)-breached)/max(len(df),1)*100, 2)
    }

# ════════════════════════════════════════════════════════════
# PRODUCTION ENDPOINTS
# ════════════════════════════════════════════════════════════
@app.get("/production/summary", tags=["Production"])
def production_summary(user=Depends(require_role("Production","Management"))):
    df = load("production")
    if df.empty:
        raise HTTPException(404, "Production data not found")
    for col in ["Efficiency %","Defects","Downtime (Hrs)","Actual Qty","Target Qty"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    defect_rate = round(float(df["Defects"].sum()/max(df["Actual Qty"].sum(),1)*100), 2)
    oee = round(float(df["Efficiency %"].mean()/100 * (1-defect_rate/100) * 100), 2)
    return {
        "total_batches":  len(df),
        "avg_efficiency": round(float(df["Efficiency %"].mean()), 2),
        "total_defects":  int(df["Defects"].sum()),
        "defect_rate":    defect_rate,
        "oee":            oee,
        "total_downtime": round(float(df["Downtime (Hrs)"].sum()), 2),
        "completed":      int(len(df[df["Status"]=="Completed"])) if "Status" in df.columns else 0,
        "halted":         int(len(df[df["Status"]=="Halted"])) if "Status" in df.columns else 0,
    }

@app.get("/production/shift-performance", tags=["Production"])
def shift_performance(user=Depends(require_role("Production","Management"))):
    df = load("production")
    df["Efficiency %"] = pd.to_numeric(df["Efficiency %"], errors="coerce").fillna(0)
    result = df.groupby("Shift")["Efficiency %"].mean().round(2).to_dict() if "Shift" in df.columns else {}
    return result

# ════════════════════════════════════════════════════════════
# HEALTH CHECK
# ════════════════════════════════════════════════════════════
@app.get("/", tags=["Health"])
def root():
    return {"status": "running", "api": "Automation Analytics", "version": "1.0.0", "docs": "/docs"}

@app.get("/health", tags=["Health"])
def health():
    files = ["sales_data.csv","hr_data.csv","finance_data.csv",
             "inventory_data.csv","service_data.csv","production_data.csv"]
    status = {f.replace("_data.csv",""): (DATA_DIR/f).exists() for f in files}
    return {"status": "healthy", "data_files": status, "timestamp": datetime.now().isoformat()}
