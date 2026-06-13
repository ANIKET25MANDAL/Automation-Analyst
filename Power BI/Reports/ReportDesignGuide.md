# ============================================================
# POWER BI REPORT STRUCTURE & DESIGN GUIDE
# All Departments - Pages, Visuals, KPIs, Drill-Down Config
# ============================================================

## ═══════════════════════════════════════
## PAGE 1: MANAGEMENT EXECUTIVE DASHBOARD
## ═══════════════════════════════════════

### KPI Cards (Row 1):
| Card | Measure | Format | Alert |
|------|---------|--------|-------|
| Total Revenue | [Revenue YTD] | ₹#,##0 | Red if < target |
| Business Health | [Overall Business Health Score] | 0.0% | Color by label |
| Open Tickets | [Open Tickets] | #,##0 | Red if > 50 |
| Production Efficiency | [Avg Efficiency %] | 0.00% | Red if < 75% |
| Inventory Health | [Inventory Health] | Text | By label |
| Net Profit | [Net Profit] | ₹#,##0 | Red if negative |

### Visuals (Row 2-3):
- Clustered Bar: Revenue by Region (Sales[Region] vs [Total Revenue])
- Line Chart: Revenue trend 12 months (DateTable[YearMonth] vs [Revenue MTD])
- Donut: Ticket status distribution (Service[Status])
- Gauge: Sales Target Achievement ([Sales Target Achieved %], max=1)
- Table: Top 10 Sales Reps ([Rep Name], [Total Revenue], [Sales Target Achieved %])
- Card: [Business Health Label]

### Slicers:
- DateTable[Financial Year] (dropdown)
- DateTable[Month Name] (multi-select)
- Department (cross-filter all visuals)

### Drill-Down:
- Revenue: Year → Quarter → Month → Day
- Region: Region → Country → City (if available)

---

## ═══════════════════════════════════════
## PAGE 2: SALES DASHBOARD
## ═══════════════════════════════════════

### KPI Cards:
- [Total Revenue], [Revenue MTD], [Revenue YTD], [Revenue MOM %], [Avg Order Value], [Total Transactions]

### Visuals:
- Line + Clustered Column: Monthly Revenue vs Target
- Matrix: Sales[Rep Name] × Sales[Region] → [Total Revenue] (with subtotals)
- Scatter: [Avg Order Value] vs [Total Transactions] by Rep
- Bar: Revenue by Product Category
- Waterfall: Revenue contribution by region
- Slicer: Date range, Region, Category, Rep Name

### Conditional Formatting:
- Matrix cells: Green/Yellow/Red based on target %
- MOM %: Arrow up/down with color

---

## ═══════════════════════════════════════
## PAGE 3: SERVICE OPERATIONS DASHBOARD
## ═══════════════════════════════════════

### KPI Cards:
- [Total Tickets], [Open Tickets], [Resolved Tickets], [Resolution Rate %], [Avg TAT Days], [CSAT Score], [SLA Compliance %]

### Visuals:
- Funnel: Ticket stages (Open → In Progress → Resolved → Closed)
- Bar: Tickets by Issue Type
- Heatmap Matrix: Tickets by Priority × Status
- Line: Daily ticket volume trend
- Gauge: CSAT Score (0-5)
- Table: Escalated & Critical tickets (ID, Customer, Days Open)

### Drill-Down: Issue Type → Sub-type → Individual Ticket

---

## ═══════════════════════════════════════
## PAGE 4: HR ANALYTICS DASHBOARD
## ═══════════════════════════════════════

### KPI Cards:
- [Total Employees], [Active Employees], [Attrition Rate %], [Total Payroll], [Appraisals Due], [Low Leave Balance]

### Visuals:
- Treemap: Headcount by Department
- Bar: Salary distribution by Designation
- Donut: Employee status split
- Line: Monthly attrition trend
- Table: Employees with upcoming appraisals
- Card: [Avg Salary], [Total Payroll]

---

## ═══════════════════════════════════════
## PAGE 5: FINANCE DASHBOARD
## ═══════════════════════════════════════

### KPI Cards:
- [Total Income], [Total Expense], [Net Profit], [Profit Margin %], [Income MTD], [Expense MTD], [Net MTD]

### Visuals:
- Waterfall: Income vs Expense vs Net (by month)
- Stacked Bar: Expense by Department × Account Head
- Line: Monthly profit trend
- Pie: Income sources breakdown
- Table: Pending approvals list
- Gauge: Profit Margin (target: 20%)

---

## ═══════════════════════════════════════
## PAGE 6: INVENTORY DASHBOARD
## ═══════════════════════════════════════

### KPI Cards:
- [Total SKUs], [Total Stock Value], [Low Stock Items], [Out of Stock Items], [Stock Adequacy %], [Avg Stock Turnover]

### Visuals:
- Table: Low Stock / OOS items with reorder levels (conditional red/yellow)
- Bar: Stock Value by Category
- Gauge: Stock Adequacy %
- Scatter: Current Stock vs Reorder Level by SKU
- Card: [Inventory Health]
- Treemap: Total Value by Category

---

## ═══════════════════════════════════════
## PAGE 7: PRODUCTION DASHBOARD
## ═══════════════════════════════════════

### KPI Cards:
- [Avg Efficiency %], [Total Defects], [Defect Rate %], [Total Downtime Hours], [OEE], [Completed Batches], [Halted Batches]

### Visuals:
- Line: Efficiency trend by date/shift
- Bar: Defects by Product
- Gauge: OEE (target: 85%)
- Heatmap: Efficiency by Shift × Day
- Table: Halted batches with cause
- Line + Bar: Target vs Actual output

---

## ═══════════════════════════════════════
## DRILL-THROUGH PAGES
## ═══════════════════════════════════════

### Sales Rep Detail (Drill-through from Sales page):
- Filter: Rep Name
- Show: Monthly trend, product mix, region performance, top customers

### Ticket Detail (Drill-through from Service page):
- Filter: Ticket ID or Customer
- Show: Full history, TAT timeline, resolution notes

### Employee Detail (Drill-through from HR page):
- Filter: Emp ID
- Show: Leave history, appraisal timeline, salary trend

---

## ═══════════════════════════════════════
## TOOLTIP PAGES
## ═══════════════════════════════════════
- Revenue Tooltip: Mini line chart + MOM% on hover over bars
- Inventory Tooltip: SKU details + stock level indicator on hover
- Ticket Tooltip: Customer info + priority on hover

---

## ═══════════════════════════════════════
## MOBILE LAYOUT NOTES
## ═══════════════════════════════════════
- Enable Mobile View for pages 1, 2, 5
- Priority visuals for mobile: KPI cards, Gauge, single bar chart
- Use bookmarks for "Summary" vs "Detail" toggle

---

## ═══════════════════════════════════════
## DATA REFRESH SETTINGS
## ═══════════════════════════════════════
- Sales, Service, Inventory: Daily at 6:00 AM
- HR, Finance: Daily at 7:00 AM
- Production: Every 4 hours
- MIS Summary: Before 8:00 AM daily
- Incremental Refresh: Enable for Sales & Finance (> 1M rows)
