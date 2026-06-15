"""
================================================================
IMPROVEMENT 1 — DATABASE CONNECTOR
MySQL / PostgreSQL — Real Database instead of CSV
================================================================
Install: pip install sqlalchemy pymysql psycopg2-binary pandas
"""

import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
from pathlib import Path
import os

# ── Config — Change these to your DB credentials ─────────────
DB_CONFIG = {
    "type":     os.getenv("DB_TYPE",     "mysql"),       # mysql or postgresql
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     os.getenv("DB_PORT",     "3306"),
    "name":     os.getenv("DB_NAME",     "automation_db"),
    "user":     os.getenv("DB_USER",     "root"),
    "password": os.getenv("DB_PASSWORD", "your_password"),
}

# ── Connection ────────────────────────────────────────────────
def get_engine():
    cfg = DB_CONFIG
    if cfg["type"] == "mysql":
        url = f"mysql+pymysql://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}/{cfg['name']}"
    else:
        url = f"postgresql+psycopg2://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}/{cfg['name']}"
    return create_engine(url, pool_pre_ping=True)

def test_connection() -> bool:
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[OK] Database connected successfully.")
        return True
    except Exception as e:
        print(f"[ERROR] Connection failed: {e}")
        return False

# ── Table Definitions (CREATE IF NOT EXISTS) ──────────────────
TABLES = {
    "sales": """
        CREATE TABLE IF NOT EXISTS sales (
            id INT AUTO_INCREMENT PRIMARY KEY,
            date DATE, rep_name VARCHAR(100), region VARCHAR(50),
            product VARCHAR(100), category VARCHAR(50),
            qty INT, unit_price DECIMAL(12,2), total DECIMAL(12,2),
            status VARCHAR(50), notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
    "hr": """
        CREATE TABLE IF NOT EXISTS hr (
            id INT AUTO_INCREMENT PRIMARY KEY,
            emp_id VARCHAR(20) UNIQUE, name VARCHAR(100),
            department VARCHAR(50), designation VARCHAR(100),
            join_date DATE, salary DECIMAL(12,2),
            leave_balance INT, status VARCHAR(30), appraisal_due DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
    "finance": """
        CREATE TABLE IF NOT EXISTS finance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            date DATE, voucher_no VARCHAR(30) UNIQUE,
            type VARCHAR(30), department VARCHAR(50),
            account_head VARCHAR(100), amount DECIMAL(14,2),
            tax DECIMAL(12,2), net_amount DECIMAL(14,2),
            approved_by VARCHAR(100), status VARCHAR(30),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
    "inventory": """
        CREATE TABLE IF NOT EXISTS inventory (
            id INT AUTO_INCREMENT PRIMARY KEY,
            sku VARCHAR(30) UNIQUE, item_name VARCHAR(100),
            category VARCHAR(50), stock_in INT, stock_out INT,
            current_stock INT, reorder_level INT,
            unit_cost DECIMAL(12,2), total_value DECIMAL(14,2),
            status VARCHAR(30),
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )""",
    "service": """
        CREATE TABLE IF NOT EXISTS service (
            id INT AUTO_INCREMENT PRIMARY KEY,
            ticket_id VARCHAR(20) UNIQUE, date DATE,
            customer VARCHAR(100), issue_type VARCHAR(50),
            priority VARCHAR(20), assigned_to VARCHAR(100),
            status VARCHAR(30), resolution TEXT,
            tat_days INT, satisfaction INT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
    "production": """
        CREATE TABLE IF NOT EXISTS production (
            id INT AUTO_INCREMENT PRIMARY KEY,
            date DATE, batch_no VARCHAR(30) UNIQUE,
            product VARCHAR(100), target_qty INT, actual_qty INT,
            defects INT, efficiency_pct DECIMAL(6,2),
            downtime_hrs DECIMAL(6,2), shift VARCHAR(20), status VARCHAR(30),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
    "audit_log": """
        CREATE TABLE IF NOT EXISTS audit_log (
            id INT AUTO_INCREMENT PRIMARY KEY,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            user_email VARCHAR(100), table_name VARCHAR(50),
            record_id VARCHAR(50), action VARCHAR(20),
            old_value TEXT, new_value TEXT
        )""",
    "approvals": """
        CREATE TABLE IF NOT EXISTS approvals (
            id INT AUTO_INCREMENT PRIMARY KEY,
            request_id VARCHAR(30) UNIQUE, date DATE,
            requester VARCHAR(100), department VARCHAR(50),
            type VARCHAR(50), amount DECIMAL(12,2),
            description TEXT, status VARCHAR(30),
            approver VARCHAR(100), comments TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )"""
}

def setup_database():
    """Create all tables in the database"""
    engine = get_engine()
    with engine.connect() as conn:
        for table, ddl in TABLES.items():
            conn.execute(text(ddl))
            conn.commit()
            print(f"  [OK] Table '{table}' ready.")
    print("[OK] All tables created.")

# ── CSV to DB Migration ───────────────────────────────────────
CSV_TO_TABLE = {
    "sales_data.csv":      ("sales",      {"Rep Name":"rep_name","Unit Price":"unit_price"}),
    "hr_data.csv":         ("hr",         {"Emp ID":"emp_id","Join Date":"join_date","Leave Balance":"leave_balance","Appraisal Due":"appraisal_due"}),
    "finance_data.csv":    ("finance",    {"Voucher No":"voucher_no","Account Head":"account_head","Net Amount":"net_amount","Approved By":"approved_by"}),
    "inventory_data.csv":  ("inventory",  {"Item Name":"item_name","Stock In":"stock_in","Stock Out":"stock_out","Current Stock":"current_stock","Reorder Level":"reorder_level","Unit Cost":"unit_cost","Total Value":"total_value"}),
    "service_data.csv":    ("service",    {"Ticket ID":"ticket_id","Issue Type":"issue_type","Assigned To":"assigned_to","TAT (Days)":"tat_days"}),
    "production_data.csv": ("production", {"Batch No":"batch_no","Target Qty":"target_qty","Actual Qty":"actual_qty","Efficiency %":"efficiency_pct","Downtime (Hrs)":"downtime_hrs"}),
}

def migrate_csv_to_db(data_dir="./data"):
    """Load all CSVs into database tables"""
    engine  = get_engine()
    data_path = Path(data_dir)
    for filename, (table, col_map) in CSV_TO_TABLE.items():
        path = data_path / filename
        if not path.exists():
            print(f"  [SKIP] {filename} not found.")
            continue
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_").str.replace("(", "").str.replace(")", "").str.replace("%","pct")
        for old, new in col_map.items():
            old_norm = old.lower().replace(" ","_").replace("(","").replace(")","").replace("%","pct")
            if old_norm in df.columns:
                df.rename(columns={old_norm: new}, inplace=True)
        df.to_sql(table, engine, if_exists="append", index=False)
        print(f"  [OK] {len(df)} rows loaded into '{table}'.")

# ── CRUD Operations ───────────────────────────────────────────
def read_table(table: str, filters: dict = None) -> pd.DataFrame:
    engine = get_engine()
    query  = f"SELECT * FROM {table}"
    if filters:
        conditions = " AND ".join([f"{k} = :{k}" for k in filters])
        query += f" WHERE {conditions}"
    return pd.read_sql(text(query), engine, params=filters or {})

def insert_record(table: str, data: dict):
    engine  = get_engine()
    cols    = ", ".join(data.keys())
    vals    = ", ".join([f":{k}" for k in data.keys()])
    with engine.connect() as conn:
        conn.execute(text(f"INSERT INTO {table} ({cols}) VALUES ({vals})"), data)
        conn.commit()

def update_record(table: str, record_id: int, data: dict):
    engine  = get_engine()
    sets    = ", ".join([f"{k} = :{k}" for k in data.keys()])
    data["_id"] = record_id
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE {table} SET {sets} WHERE id = :_id"), data)
        conn.commit()

def delete_record(table: str, record_id: int):
    engine = get_engine()
    with engine.connect() as conn:
        conn.execute(text(f"DELETE FROM {table} WHERE id = :id"), {"id": record_id})
        conn.commit()

def run_query(sql: str, params: dict = None) -> pd.DataFrame:
    engine = get_engine()
    return pd.read_sql(text(sql), engine, params=params or {})

def log_action(user: str, table: str, record_id: str, action: str, old=None, new=None):
    insert_record("audit_log", {
        "user_email":  user,
        "table_name":  table,
        "record_id":   str(record_id),
        "action":      action,
        "old_value":   str(old) if old else "",
        "new_value":   str(new) if new else "",
    })

# ── Quick KPI Queries ─────────────────────────────────────────
def kpi_total_revenue() -> float:
    return run_query("SELECT SUM(total) as rev FROM sales")["rev"].iloc[0] or 0

def kpi_open_tickets() -> int:
    return run_query("SELECT COUNT(*) as c FROM service WHERE status='Open'")["c"].iloc[0] or 0

def kpi_low_stock() -> int:
    return run_query("SELECT COUNT(*) as c FROM inventory WHERE current_stock <= reorder_level")["c"].iloc[0] or 0

def kpi_net_profit() -> float:
    inc = run_query("SELECT SUM(net_amount) as v FROM finance WHERE type='Income'")["v"].iloc[0] or 0
    exp = run_query("SELECT SUM(net_amount) as v FROM finance WHERE type='Expense'")["v"].iloc[0] or 0
    return inc - exp

if __name__ == "__main__":
    print("Testing DB connection...")
    if test_connection():
        setup_database()
        migrate_csv_to_db()
        print(f"\nTotal Revenue : Rs {kpi_total_revenue():,.0f}")
        print(f"Open Tickets  : {kpi_open_tickets()}")
        print(f"Low Stock     : {kpi_low_stock()}")
        print(f"Net Profit    : Rs {kpi_net_profit():,.0f}")
