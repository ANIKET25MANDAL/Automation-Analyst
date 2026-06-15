"""
================================================================
IMPROVEMENT 6 — SCHEDULER + PDF REPORT GENERATOR
Windows Task Scheduler Config + Professional PDF Reports
================================================================
Install: pip install reportlab fpdf2
"""

import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime
import pandas as pd

BASE_DIR   = Path(__file__).parent.parent.parent / "MIS Reports"
REPORT_DIR = BASE_DIR / "reports"
SCRIPT_DIR = Path(__file__).parent.parent.parent / "MIS Reports"
PYTHON_EXE = sys.executable

# ================================================================
# PART 1 — WINDOWS TASK SCHEDULER
# ================================================================

TASKS = [
    {
        "name":     "AutoAnalytics_DailyMIS",
        "script":   str(SCRIPT_DIR / "MISReportGenerator.py"),
        "schedule": "DAILY",
        "time":     "07:30",
        "desc":     "Generate Daily MIS Excel Reports"
    },
    {
        "name":     "AutoAnalytics_Pipeline",
        "script":   str(SCRIPT_DIR / "pipeline_runner.py"),
        "schedule": "DAILY",
        "time":     "07:00",
        "desc":     "Run Data Transformation Pipeline"
    },
    {
        "name":     "AutoAnalytics_MasterRun",
        "script":   str(SCRIPT_DIR / "master_automation.py"),
        "schedule": "DAILY",
        "time":     "08:00",
        "desc":     "Run Full Master Automation (All Roles)"
    },
    {
        "name":     "AutoAnalytics_WeeklyReport",
        "script":   str(SCRIPT_DIR / "master_automation.py"),
        "schedule": "WEEKLY",
        "day":      "MON",
        "time":     "08:30",
        "desc":     "Generate Weekly Performance Reports"
    },
]

def create_task(task: dict) -> bool:
    name   = task["name"]
    script = task["script"]
    time   = task["time"]
    cmd    = f'"{PYTHON_EXE}" "{script}"'

    if task["schedule"] == "DAILY":
        schtasks_cmd = (
            f'schtasks /Create /TN "{name}" /TR "{cmd}" '
            f'/SC DAILY /ST {time} /F /RL HIGHEST'
        )
    elif task["schedule"] == "WEEKLY":
        day = task.get("day", "MON")
        schtasks_cmd = (
            f'schtasks /Create /TN "{name}" /TR "{cmd}" '
            f'/SC WEEKLY /D {day} /ST {time} /F /RL HIGHEST'
        )
    else:
        return False

    result = subprocess.run(schtasks_cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"  [OK] Task created: {name} @ {time}")
        return True
    else:
        print(f"  [ERROR] {name}: {result.stderr.strip()}")
        return False

def setup_all_tasks():
    print("=" * 55)
    print("  SETTING UP WINDOWS TASK SCHEDULER")
    print("=" * 55)
    for task in TASKS:
        create_task(task)

def list_tasks():
    print("\n  Scheduled Tasks:")
    result = subprocess.run('schtasks /Query /FO LIST /TN "AutoAnalytics*"',
                            shell=True, capture_output=True, text=True)
    print(result.stdout if result.stdout else "  No tasks found.")

def delete_all_tasks():
    for task in TASKS:
        subprocess.run(f'schtasks /Delete /TN "{task["name"]}" /F',
                       shell=True, capture_output=True)
    print("  [OK] All AutoAnalytics tasks removed.")

def run_task_now(task_name: str):
    result = subprocess.run(f'schtasks /Run /TN "{task_name}"',
                            shell=True, capture_output=True, text=True)
    print(f"  [RUN] {task_name}: {'OK' if result.returncode==0 else result.stderr}")


# ================================================================
# PART 2 — PDF REPORT GENERATOR
# ================================================================

def generate_pdf_report(dept: str, data: dict, output_path: str = None):
    """Generate a PDF report using reportlab"""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        if not output_path:
            output_path = str(REPORT_DIR / f"{dept}_Report_{datetime.now().strftime('%Y%m%d')}.pdf")

        doc    = SimpleDocTemplate(output_path, pagesize=A4,
                                   rightMargin=2*cm, leftMargin=2*cm,
                                   topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        story  = []

        # ── Header ───────────────────────────────────────────
        title_style = ParagraphStyle("Title", parent=styles["Title"],
                                     fontSize=18, textColor=colors.HexColor("#1565C0"),
                                     spaceAfter=6)
        sub_style   = ParagraphStyle("Sub", parent=styles["Normal"],
                                     fontSize=10, textColor=colors.grey, spaceAfter=20)

        story.append(Paragraph(f"{dept} Performance Report", title_style))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}", sub_style))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1565C0")))
        story.append(Spacer(1, 0.4*cm))

        # ── KPI Table ─────────────────────────────────────────
        story.append(Paragraph("Key Performance Indicators", styles["Heading2"]))
        story.append(Spacer(1, 0.2*cm))

        table_data = [["Metric", "Value", "Status"]]
        for key, val in data.items():
            if isinstance(val, dict): continue
            metric = key.replace("_"," ").title()
            value  = f"Rs {val:,.0f}" if "revenue" in key.lower() or "profit" in key.lower() or "payroll" in key.lower() else str(val)
            status = "OK"
            table_data.append([metric, value, status])

        if len(table_data) > 1:
            t = Table(table_data, colWidths=[8*cm, 5*cm, 4*cm])
            t.setStyle(TableStyle([
                ("BACKGROUND",    (0,0), (-1,0),  colors.HexColor("#1565C0")),
                ("TEXTCOLOR",     (0,0), (-1,0),  colors.white),
                ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
                ("FONTSIZE",      (0,0), (-1,0),  11),
                ("ALIGN",         (0,0), (-1,-1), "LEFT"),
                ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, colors.HexColor("#EEF2FF")]),
                ("GRID",          (0,0), (-1,-1), 0.5, colors.lightgrey),
                ("FONTSIZE",      (0,1), (-1,-1), 10),
                ("TOPPADDING",    (0,0), (-1,-1), 7),
                ("BOTTOMPADDING", (0,0), (-1,-1), 7),
            ]))
            story.append(t)

        story.append(Spacer(1, 0.5*cm))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.lightgrey))
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(
            "Auto-generated by Automation Analytics System | Confidential",
            ParagraphStyle("Footer", parent=styles["Normal"],
                           fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
        ))

        doc.build(story)
        print(f"  [PDF] Saved: {output_path}")
        return output_path

    except ImportError:
        print("  [SKIP] reportlab not installed. Run: pip install reportlab")
        return None


def generate_all_pdfs():
    """Generate PDF reports for all departments using latest data"""
    sys.path.insert(0, str(SCRIPT_DIR))
    try:
        from master_automation import SalesRole, HRRole, FinanceRole, InventoryRole, ServiceRole, ProductionRole
        depts = {
            "Sales":      SalesRole().ytd_report(),
            "HR":         HRRole().headcount_summary(),
            "Finance":    FinanceRole().pl_summary(),
            "Inventory":  InventoryRole().stock_summary(),
            "Service":    ServiceRole().ticket_summary(),
            "Production": ProductionRole().batch_summary(),
        }
        for dept, data in depts.items():
            generate_pdf_report(dept, data)
    except Exception as e:
        print(f"  [ERROR] {e}")


# ── Run ───────────────────────────────────────────────────────
if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "schedule"

    if arg == "schedule":
        setup_all_tasks()
    elif arg == "list":
        list_tasks()
    elif arg == "delete":
        delete_all_tasks()
    elif arg == "pdf":
        generate_all_pdfs()
    elif arg == "all":
        setup_all_tasks()
        generate_all_pdfs()
    else:
        print("Usage: python scheduler_pdf.py [schedule|list|delete|pdf|all]")
