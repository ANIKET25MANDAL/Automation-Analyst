"""
================================================================
IMPROVEMENT 5 — EMAIL AUTOMATION (SMTP)
Auto-send Reports, Alerts, Notifications via Gmail/Outlook
================================================================
Install: pip install python-dotenv pandas
Setup:   Fill SMTP credentials in .env file
"""

import smtplib
import os
import pandas as pd
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── SMTP Config ───────────────────────────────────────────────
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "your_email@gmail.com")
SMTP_PASS = os.getenv("SMTP_PASS", "your_app_password")

# ── Department Emails ─────────────────────────────────────────
DEPT_EMAILS = {
    "admin":       os.getenv("ADMIN_EMAIL",      "admin@company.com"),
    "sales":       os.getenv("SALES_EMAIL",      "sales@company.com"),
    "hr":          os.getenv("HR_EMAIL",         "hr@company.com"),
    "finance":     os.getenv("FINANCE_EMAIL",    "finance@company.com"),
    "inventory":   os.getenv("INVENTORY_EMAIL",  "inventory@company.com"),
    "service":     os.getenv("SERVICE_EMAIL",    "service@company.com"),
    "production":  os.getenv("PRODUCTION_EMAIL", "production@company.com"),
    "management":  os.getenv("MGMT_EMAIL",       "management@company.com"),
    "procurement": os.getenv("PROC_EMAIL",       "procurement@company.com"),
}

REPORT_DIR = Path(__file__).parent.parent.parent / "MIS Reports" / "reports"

# ── Core Email Sender ─────────────────────────────────────────
class EmailSender:

    def send(self, to: str, subject: str, html_body: str,
             cc: str = None, attachments: list = None) -> bool:
        try:
            msg = MIMEMultipart("alternative")
            msg["From"]    = SMTP_USER
            msg["To"]      = to
            msg["Subject"] = subject
            if cc:
                msg["Cc"] = cc

            msg.attach(MIMEText(html_body, "html"))

            if attachments:
                for file_path in attachments:
                    path = Path(file_path)
                    if path.exists():
                        with open(path, "rb") as f:
                            part = MIMEBase("application", "octet-stream")
                            part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header("Content-Disposition", f'attachment; filename="{path.name}"')
                        msg.attach(part)

            recipients = [to] + ([cc] if cc else [])
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
                server.starttls()
                server.login(SMTP_USER, SMTP_PASS)
                server.sendmail(SMTP_USER, recipients, msg.as_string())
            print(f"  [SENT] {subject} -> {to}")
            return True
        except Exception as e:
            print(f"  [ERROR] Email failed: {e}")
            return False

    def send_bulk(self, recipients: list, subject: str, html_body: str) -> dict:
        results = {}
        for email in recipients:
            results[email] = self.send(email, subject, html_body)
        return results


# ── HTML Templates ────────────────────────────────────────────
class EmailTemplates:

    @staticmethod
    def base(title: str, color: str, content: str) -> str:
        return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>
  body{{font-family:Segoe UI,Arial;background:#f5f5f5;margin:0;padding:20px}}
  .wrap{{max-width:680px;margin:auto;background:white;border-radius:10px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.1)}}
  .hdr{{background:linear-gradient(135deg,{color},{color}cc);color:white;padding:20px 24px}}
  .hdr h2{{margin:0;font-size:1.2rem}} .hdr p{{margin:4px 0 0;opacity:.8;font-size:.82rem}}
  .body{{padding:20px 24px}}
  table{{width:100%;border-collapse:collapse;font-size:.85rem;margin:10px 0}}
  th{{background:#f0f0f0;padding:8px 12px;text-align:left;font-weight:600}}
  td{{padding:8px 12px;border-bottom:1px solid #f5f5f5}}
  .kpi{{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}}
  .kcard{{flex:1;min-width:130px;background:#f8f9fa;border-radius:8px;padding:10px 14px;border-left:3px solid {color}}}
  .kcard .lb{{font-size:.7rem;color:#888;text-transform:uppercase}}
  .kcard .vl{{font-size:1.1rem;font-weight:700;margin-top:2px}}
  .badge{{padding:2px 8px;border-radius:12px;font-size:.75rem;font-weight:600}}
  .red{{background:#ffebee;color:#c62828}} .green{{background:#e8f5e9;color:#2e7d32}} .yellow{{background:#fff8e1;color:#f57f17}}
  .footer{{padding:12px 24px;background:#f9f9f9;font-size:.72rem;color:#aaa;text-align:center}}
</style></head><body>
<div class="wrap">
  <div class="hdr"><h2>{title}</h2><p>Generated: {datetime.now().strftime("%d %b %Y, %I:%M %p")}</p></div>
  <div class="body">{content}</div>
  <div class="footer">Auto-generated by Automation Analytics System &nbsp;|&nbsp; Do not reply to this email</div>
</div></body></html>"""

    @classmethod
    def daily_mis(cls, stats: dict) -> str:
        content = f"""
        <div class="kpi">
          <div class="kcard"><div class="lb">Revenue</div><div class="vl">Rs {stats.get('revenue',0):,.0f}</div></div>
          <div class="kcard"><div class="lb">Open Tickets</div><div class="vl">{stats.get('open_tickets',0)}</div></div>
          <div class="kcard"><div class="lb">Low Stock</div><div class="vl">{stats.get('low_stock',0)}</div></div>
          <div class="kcard"><div class="lb">Pending Approvals</div><div class="vl">{stats.get('pending_approvals',0)}</div></div>
        </div>
        <table>
          <tr><th>Metric</th><th>Value</th><th>Status</th></tr>
          <tr><td>Net Profit</td><td>Rs {stats.get('net_profit',0):,.0f}</td>
              <td><span class="badge {'green' if stats.get('net_profit',0)>0 else 'red'}">{'Positive' if stats.get('net_profit',0)>0 else 'Negative'}</span></td></tr>
          <tr><td>Avg Efficiency</td><td>{stats.get('avg_efficiency',0)}%</td>
              <td><span class="badge {'green' if stats.get('avg_efficiency',0)>=85 else 'yellow'}">{'Good' if stats.get('avg_efficiency',0)>=85 else 'Below Target'}</span></td></tr>
          <tr><td>SLA Compliance</td><td>{stats.get('sla_compliance',0)}%</td>
              <td><span class="badge {'green' if stats.get('sla_compliance',0)>=90 else 'red'}">{'Compliant' if stats.get('sla_compliance',0)>=90 else 'Breach'}</span></td></tr>
          <tr><td>Out of Stock Items</td><td>{stats.get('out_of_stock',0)}</td>
              <td><span class="badge {'red' if stats.get('out_of_stock',0)>0 else 'green'}">{'Action Required' if stats.get('out_of_stock',0)>0 else 'OK'}</span></td></tr>
        </table>"""
        return cls.base("Daily MIS Report", "#1565C0", content)

    @classmethod
    def alert(cls, alert_type: str, message: str, severity: str = "HIGH") -> str:
        colors = {"HIGH":"#c62828","MEDIUM":"#f57f17","LOW":"#1565C0","INFO":"#2e7d32"}
        color  = colors.get(severity, "#c62828")
        content = f"""
        <div style="background:#fff8e1;border-left:4px solid {color};padding:12px 16px;border-radius:4px;margin:10px 0">
          <strong style="color:{color}">[{severity}] {alert_type}</strong><br><br>
          {message}
        </div>
        <p style="color:#666;font-size:.85rem">Please take immediate action if required.</p>"""
        return cls.base(f"Alert: {alert_type}", color, content)

    @classmethod
    def inventory_reorder(cls, items: list) -> str:
        rows = "".join([f"<tr><td>{i.get('SKU','')}</td><td>{i.get('Item Name','')}</td>"
                        f"<td>{i.get('Current Stock',0)}</td><td>{i.get('Reorder Level',0)}</td></tr>" for i in items])
        content = f"""
        <p>The following items require immediate reordering:</p>
        <table><tr><th>SKU</th><th>Item Name</th><th>Current Stock</th><th>Reorder Level</th></tr>{rows}</table>"""
        return cls.base("Procurement Reorder Alert", "#E65100", content)

    @classmethod
    def sla_breach(cls, tickets: list) -> str:
        rows = "".join([f"<tr><td>{t.get('Ticket ID','')}</td><td>{t.get('Customer','')}</td>"
                        f"<td><span class='badge red'>{t.get('Priority','')}</span></td>"
                        f"<td>{t.get('TAT (Days)',0)} days</td></tr>" for t in tickets])
        content = f"""
        <p>The following tickets have breached SLA:</p>
        <table><tr><th>Ticket ID</th><th>Customer</th><th>Priority</th><th>TAT</th></tr>{rows}</table>"""
        return cls.base("SLA Breach Alert", "#B71C1C", content)

    @classmethod
    def appraisal_reminder(cls, employees: list) -> str:
        rows = "".join([f"<tr><td>{e.get('Name','')}</td><td>{e.get('Department','')}</td>"
                        f"<td>{e.get('Appraisal Due','')}</td></tr>" for e in employees])
        content = f"""
        <p>The following employees have appraisals due within 30 days:</p>
        <table><tr><th>Name</th><th>Department</th><th>Due Date</th></tr>{rows}</table>"""
        return cls.base("Appraisal Reminder", "#1B5E20", content)

    @classmethod
    def finance_summary(cls, data: dict) -> str:
        content = f"""
        <div class="kpi">
          <div class="kcard"><div class="lb">Income</div><div class="vl">Rs {data.get('income',0):,.0f}</div></div>
          <div class="kcard"><div class="lb">Expense</div><div class="vl">Rs {data.get('expense',0):,.0f}</div></div>
          <div class="kcard"><div class="lb">Net Profit</div><div class="vl">Rs {data.get('net_profit',0):,.0f}</div></div>
          <div class="kcard"><div class="lb">Margin</div><div class="vl">{data.get('profit_margin',0)}%</div></div>
        </div>
        <p>Pending Approvals: <strong>{data.get('pending_approvals',0)}</strong></p>"""
        return cls.base("Finance Daily Summary", "#4A148C", content)


# ── Automated Alert Dispatcher ────────────────────────────────
class AlertDispatcher:

    def __init__(self):
        self.sender    = EmailSender()
        self.templates = EmailTemplates()
        self.data_dir  = Path(__file__).parent.parent.parent / "MIS Reports" / "data"

    def _load(self, dept):
        path = self.data_dir / f"{dept}_data.csv"
        return pd.read_csv(path) if path.exists() else pd.DataFrame()

    def send_daily_mis(self, stats: dict = None):
        if stats is None:
            stats = self._build_stats()
        html = self.templates.daily_mis(stats)
        self.sender.send(
            to=DEPT_EMAILS["management"],
            cc=DEPT_EMAILS["admin"],
            subject=f"Daily MIS Report - {datetime.now().strftime('%d %b %Y')}",
            html_body=html,
            attachments=[str(REPORT_DIR / f"MIS_Daily_{datetime.now().strftime('%Y%m%d')}.xlsx")]
        )

    def send_inventory_alerts(self):
        df = self._load("inventory")
        if df.empty: return
        df["Current Stock"] = pd.to_numeric(df["Current Stock"], errors="coerce").fillna(0)
        df["Reorder Level"] = pd.to_numeric(df["Reorder Level"], errors="coerce").fillna(0)
        low = df[df["Current Stock"] <= df["Reorder Level"]]
        if not low.empty:
            html = self.templates.inventory_reorder(low.to_dict("records"))
            self.sender.send(DEPT_EMAILS["procurement"], "Reorder Required", html, cc=DEPT_EMAILS["inventory"])

    def send_sla_alerts(self):
        df = self._load("service")
        if df.empty: return
        df["TAT (Days)"] = pd.to_numeric(df["TAT (Days)"], errors="coerce").fillna(0)
        df["SLA_Limit"]  = df["Priority"].map({"Critical":1,"High":2,"Medium":3,"Low":5}).fillna(5)
        breached = df[df["TAT (Days)"] > df["SLA_Limit"]]
        if not breached.empty:
            html = self.templates.sla_breach(breached.to_dict("records"))
            self.sender.send(DEPT_EMAILS["service"], "SLA Breach Alert", html, cc=DEPT_EMAILS["management"])

    def send_appraisal_reminders(self):
        df = self._load("hr")
        if df.empty: return
        df["Appraisal Due"] = pd.to_datetime(df["Appraisal Due"], errors="coerce")
        today  = datetime.today()
        due    = df[(df["Appraisal Due"] - today).dt.days.between(0, 30)]
        if not due.empty:
            html = self.templates.appraisal_reminder(due[["Name","Department","Appraisal Due"]].to_dict("records"))
            self.sender.send(DEPT_EMAILS["hr"], "Appraisal Reminders", html)

    def send_finance_summary(self):
        df = self._load("finance")
        if df.empty: return
        df["Net Amount"] = pd.to_numeric(df["Net Amount"], errors="coerce").fillna(0)
        income  = df[df["Type"]=="Income"]["Net Amount"].sum() if "Type" in df.columns else 0
        expense = df[df["Type"]=="Expense"]["Net Amount"].sum() if "Type" in df.columns else 0
        data = {
            "income": income, "expense": expense,
            "net_profit": income-expense,
            "profit_margin": round((income-expense)/max(income,1)*100, 2),
            "pending_approvals": len(df[df["Status"]=="Pending"]) if "Status" in df.columns else 0
        }
        html = self.templates.finance_summary(data)
        self.sender.send(DEPT_EMAILS["finance"], "Finance Daily Summary", html, cc=DEPT_EMAILS["management"])

    def send_custom_alert(self, dept: str, subject: str, message: str, severity: str = "HIGH"):
        html = self.templates.alert(subject, message, severity)
        to   = DEPT_EMAILS.get(dept.lower(), DEPT_EMAILS["admin"])
        self.sender.send(to, f"[{severity}] {subject}", html)

    def _build_stats(self) -> dict:
        stats = {}
        sales = self._load("sales")
        if not sales.empty:
            sales["Total"] = pd.to_numeric(sales["Total"], errors="coerce").fillna(0)
            stats["revenue"] = sales["Total"].sum()
        svc = self._load("service")
        if not svc.empty and "Status" in svc.columns:
            stats["open_tickets"] = len(svc[svc["Status"]=="Open"])
        inv = self._load("inventory")
        if not inv.empty:
            inv["Current Stock"] = pd.to_numeric(inv["Current Stock"], errors="coerce").fillna(0)
            inv["Reorder Level"] = pd.to_numeric(inv["Reorder Level"], errors="coerce").fillna(0)
            stats["low_stock"]  = len(inv[inv["Current Stock"]<=inv["Reorder Level"]])
            stats["out_of_stock"]= len(inv[inv["Current Stock"]==0])
        return stats

    def run_all_alerts(self):
        print("Dispatching all automated alerts...")
        self.send_daily_mis()
        self.send_inventory_alerts()
        self.send_sla_alerts()
        self.send_appraisal_reminders()
        self.send_finance_summary()
        print("[OK] All alerts dispatched.")


if __name__ == "__main__":
    dispatcher = AlertDispatcher()
    dispatcher.run_all_alerts()
