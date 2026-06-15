"""
================================================================
IMPROVEMENT 3 — SECURITY MODULE
Login System, JWT Auth, Role-Based Access, Password Hashing
================================================================
Install: pip install python-jose passlib bcrypt python-dotenv
"""

import os
import hashlib
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt
from dotenv import load_dotenv
import pandas as pd

# ── Load .env ─────────────────────────────────────────────────
load_dotenv()

# ── Security Config ───────────────────────────────────────────
SECRET_KEY      = os.getenv("JWT_SECRET",  secrets.token_hex(32))
ALGORITHM       = "HS256"
TOKEN_EXPIRE    = int(os.getenv("TOKEN_EXPIRE_MIN", 60))
MAX_LOGIN_TRIES = 5
LOCKOUT_MINUTES = 15

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Role Permissions ──────────────────────────────────────────
ROLE_PERMISSIONS = {
    "Management":  ["sales","hr","finance","inventory","service","production","approvals","reports","admin"],
    "Sales":       ["sales","reports"],
    "HR":          ["hr","reports"],
    "Finance":     ["finance","approvals","reports"],
    "Inventory":   ["inventory","reports"],
    "Service":     ["service","reports"],
    "Production":  ["production","reports"],
    "Procurement": ["inventory","approvals","reports"],
}

# ── User Store (CSV-based — replace with DB in production) ────
USERS_FILE = Path(__file__).parent / "users.csv"

def _load_users() -> pd.DataFrame:
    if USERS_FILE.exists():
        return pd.read_csv(USERS_FILE)
    df = pd.DataFrame(columns=["email","password_hash","role","is_active","failed_attempts","locked_until"])
    df.to_csv(USERS_FILE, index=False)
    return df

def _save_users(df: pd.DataFrame):
    df.to_csv(USERS_FILE, index=False)

# ── User Management ───────────────────────────────────────────
class UserManager:

    def create_user(self, email: str, password: str, role: str) -> dict:
        """Create a new user with hashed password"""
        if role not in ROLE_PERMISSIONS:
            return {"success": False, "error": f"Invalid role. Choose from: {list(ROLE_PERMISSIONS.keys())}"}
        df = _load_users()
        if email in df["email"].values:
            return {"success": False, "error": "User already exists"}
        self._validate_password(password)
        new_user = pd.DataFrame([{
            "email":           email,
            "password_hash":   pwd_ctx.hash(password),
            "role":            role,
            "is_active":       True,
            "failed_attempts": 0,
            "locked_until":    "",
        }])
        df = pd.concat([df, new_user], ignore_index=True)
        _save_users(df)
        print(f"  [OK] User '{email}' created with role '{role}'.")
        return {"success": True, "email": email, "role": role}

    def delete_user(self, email: str) -> dict:
        df = _load_users()
        if email not in df["email"].values:
            return {"success": False, "error": "User not found"}
        df = df[df["email"] != email]
        _save_users(df)
        return {"success": True, "message": f"User '{email}' deleted."}

    def change_password(self, email: str, old_pwd: str, new_pwd: str) -> dict:
        df   = _load_users()
        mask = df["email"] == email
        if not mask.any():
            return {"success": False, "error": "User not found"}
        stored_hash = df.loc[mask, "password_hash"].values[0]
        if not pwd_ctx.verify(old_pwd, stored_hash):
            return {"success": False, "error": "Old password incorrect"}
        self._validate_password(new_pwd)
        df.loc[mask, "password_hash"] = pwd_ctx.hash(new_pwd)
        _save_users(df)
        return {"success": True, "message": "Password changed successfully."}

    def update_role(self, email: str, new_role: str) -> dict:
        if new_role not in ROLE_PERMISSIONS:
            return {"success": False, "error": "Invalid role"}
        df   = _load_users()
        mask = df["email"] == email
        if not mask.any():
            return {"success": False, "error": "User not found"}
        df.loc[mask, "role"] = new_role
        _save_users(df)
        return {"success": True, "message": f"Role updated to '{new_role}'."}

    def list_users(self) -> pd.DataFrame:
        df = _load_users()
        return df[["email","role","is_active","failed_attempts"]]

    def deactivate_user(self, email: str):
        df = _load_users()
        df.loc[df["email"]==email, "is_active"] = False
        _save_users(df)

    def _validate_password(self, password: str):
        assert len(password) >= 8,          "Password must be at least 8 characters"
        assert any(c.isupper() for c in password), "Must have uppercase letter"
        assert any(c.isdigit() for c in password), "Must have a digit"
        assert any(c in "@#$%!&*" for c in password), "Must have special character (@#$%!&*)"


# ── Authentication ────────────────────────────────────────────
class AuthManager:

    def login(self, email: str, password: str) -> dict:
        df   = _load_users()
        mask = df["email"] == email

        if not mask.any():
            return {"success": False, "error": "User not found"}

        user = df[mask].iloc[0]

        if not user["is_active"]:
            return {"success": False, "error": "Account deactivated. Contact admin."}

        # Check lockout
        if pd.notna(user["locked_until"]) and user["locked_until"]:
            locked_until = datetime.fromisoformat(str(user["locked_until"]))
            if datetime.now() < locked_until:
                remaining = int((locked_until - datetime.now()).seconds / 60)
                return {"success": False, "error": f"Account locked. Try after {remaining} minutes."}

        # Verify password
        if not pwd_ctx.verify(password, user["password_hash"]):
            # Increment failed attempts
            df.loc[mask, "failed_attempts"] = int(user["failed_attempts"]) + 1
            attempts = int(df.loc[mask, "failed_attempts"].values[0])
            if attempts >= MAX_LOGIN_TRIES:
                lockout = (datetime.now() + timedelta(minutes=LOCKOUT_MINUTES)).isoformat()
                df.loc[mask, "locked_until"] = lockout
                _save_users(df)
                return {"success": False, "error": f"Too many attempts. Account locked for {LOCKOUT_MINUTES} mins."}
            _save_users(df)
            return {"success": False, "error": f"Wrong password. {MAX_LOGIN_TRIES-attempts} attempts left."}

        # Reset failed attempts
        df.loc[mask, "failed_attempts"] = 0
        df.loc[mask, "locked_until"]    = ""
        _save_users(df)

        token = self._create_token(email, user["role"])
        return {
            "success":      True,
            "access_token": token,
            "token_type":   "bearer",
            "email":        email,
            "role":         user["role"],
            "permissions":  ROLE_PERMISSIONS.get(user["role"], []),
        }

    def verify_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return {"valid": True, "email": payload["sub"], "role": payload["role"]}
        except JWTError as e:
            return {"valid": False, "error": str(e)}

    def has_permission(self, token: str, resource: str) -> bool:
        result = self.verify_token(token)
        if not result["valid"]:
            return False
        perms = ROLE_PERMISSIONS.get(result["role"], [])
        return resource in perms

    def _create_token(self, email: str, role: str) -> str:
        payload = {
            "sub":  email,
            "role": role,
            "exp":  datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE),
            "iat":  datetime.utcnow(),
        }
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# ── Data Access Control ───────────────────────────────────────
class DataAccessControl:
    """Filter dataframes based on user role — Row-Level Security in Python"""

    def filter_sales(self, df: pd.DataFrame, role: str, user_email: str) -> pd.DataFrame:
        if role == "Management":           return df
        if role == "Sales":
            rep_name = user_email.split("@")[0].replace(".", " ").title()
            return df[df["Rep Name"].str.lower() == rep_name.lower()] if "Rep Name" in df.columns else df
        return pd.DataFrame()

    def filter_hr(self, df: pd.DataFrame, role: str, user_email: str) -> pd.DataFrame:
        if role in ["Management","HR"]: return df
        if role in ["Sales","Finance","Production","Service"]:
            dept = role
            return df[df["Department"] == dept] if "Department" in df.columns else pd.DataFrame()
        return pd.DataFrame()

    def filter_finance(self, df: pd.DataFrame, role: str, user_email: str) -> pd.DataFrame:
        if role in ["Management","Finance"]: return df
        dept = role
        return df[df["Department"] == dept] if "Department" in df.columns else pd.DataFrame()

    def filter_service(self, df: pd.DataFrame, role: str, user_email: str) -> pd.DataFrame:
        if role in ["Management","Service"]: return df
        agent = user_email.split("@")[0].replace(".", " ").title()
        return df[df["Assigned To"].str.lower() == agent.lower()] if "Assigned To" in df.columns else df

    def filter_production(self, df: pd.DataFrame, role: str, user_email: str) -> pd.DataFrame:
        if role in ["Management","Production"]: return df
        return pd.DataFrame()

    def apply(self, df: pd.DataFrame, dept: str, role: str, email: str) -> pd.DataFrame:
        filters = {
            "sales":      self.filter_sales,
            "hr":         self.filter_hr,
            "finance":    self.filter_finance,
            "service":    self.filter_service,
            "production": self.filter_production,
        }
        fn = filters.get(dept.lower())
        return fn(df, role, email) if fn else df


# ── .env Template Generator ───────────────────────────────────
def create_env_template():
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        env_path.write_text("""# ── Security ──────────────────────────────
JWT_SECRET=change-this-to-a-random-secret-key
TOKEN_EXPIRE_MIN=60

# ── Database ──────────────────────────────
DB_TYPE=mysql
DB_HOST=localhost
DB_PORT=3306
DB_NAME=automation_db
DB_USER=root
DB_PASSWORD=your_db_password

# ── Email ─────────────────────────────────
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password

# ── App ───────────────────────────────────
APP_ENV=development
ADMIN_EMAIL=admin@company.com
""")
        print("  [OK] .env template created. Fill in your credentials.")


# ── Setup Default Users ───────────────────────────────────────
def setup_default_users():
    mgr = UserManager()
    users = [
        ("admin@company.com",      "Admin@123",   "Management"),
        ("sales@company.com",      "Sales@123",   "Sales"),
        ("hr@company.com",         "HR@1234$",    "HR"),
        ("finance@company.com",    "Finance@123", "Finance"),
        ("inventory@company.com",  "Inv@1234$",   "Inventory"),
        ("service@company.com",    "Svc@1234$",   "Service"),
        ("production@company.com", "Prod@123",    "Production"),
        ("procurement@company.com","Proc@123",    "Procurement"),
    ]
    for email, pwd, role in users:
        mgr.create_user(email, pwd, role)


if __name__ == "__main__":
    create_env_template()
    print("\n=== Setting up default users ===")
    setup_default_users()

    print("\n=== Login Test ===")
    auth = AuthManager()
    result = auth.login("admin@company.com", "Admin@123")
    print(f"  Login: {result['success']}")
    if result["success"]:
        print(f"  Role:  {result['role']}")
        print(f"  Perms: {result['permissions']}")

        verified = auth.verify_token(result["access_token"])
        print(f"  Token Valid: {verified['valid']}")

    print("\n=== User List ===")
    print(UserManager().list_users().to_string(index=False))
