// ============================================================
// DEPARTMENT AUTOMATION - Data Collection, Alerts, Notifications
// ============================================================

// ── SALES AUTOMATION ─────────────────────────────────────────
function runSalesAutomation() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('Sales');
  const data = sh.getDataRange().getValues().slice(1);
  const today = new Date().toDateString();

  // Daily sales summary
  const todaySales = data.filter(r => r[0] && new Date(r[0]).toDateString() === today);
  const totalRevenue = todaySales.reduce((s, r) => s + (Number(r[7]) || 0), 0);
  const byRep = groupBy(todaySales, 1);
  const byRegion = groupBy(todaySales, 2);

  const html = `<h3>Sales Summary - ${today}</h3>
    <p><b>Total Revenue:</b> ₹${totalRevenue.toLocaleString()}</p>
    <p><b>Transactions:</b> ${todaySales.length}</p>
    <h4>By Representative:</h4>
    ${tableFromObj(byRep)}
    <h4>By Region:</h4>
    ${tableFromObj(byRegion)}`;

  MailApp.sendEmail({ to: 'sales@company.com', subject: `Sales Daily Summary - ${today}`, htmlBody: html });

  // Flag zero/negative entries
  data.forEach((row, i) => {
    if (row[7] < 0) sh.getRange(i + 2, 8).setBackground('#FFCDD2');
  });
}

// ── HR AUTOMATION ────────────────────────────────────────────
function runHRAutomation() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('HR');
  const data = sh.getDataRange().getValues().slice(1);
  const today = new Date();
  const appraisalAlerts = [];
  const leaveAlerts = [];

  data.forEach((row, i) => {
    // Appraisal due within 30 days
    const appraisalDate = new Date(row[8]);
    const daysToAppraisal = Math.ceil((appraisalDate - today) / 864e5);
    if (daysToAppraisal > 0 && daysToAppraisal <= 30) {
      appraisalAlerts.push(`${row[1]} (${row[2]}) - Due: ${row[8]}`);
      sh.getRange(i + 2, 9).setBackground('#FFF9C4');
    }
    // Leave balance below 3
    if (Number(row[6]) < 3 && row[7] === 'Active') {
      leaveAlerts.push(`${row[1]} - ${row[6]} days remaining`);
    }
  });

  if (appraisalAlerts.length > 0) {
    MailApp.sendEmail('hr@company.com', '📅 Appraisals Due Soon', appraisalAlerts.join('\n'));
  }
  if (leaveAlerts.length > 0) {
    MailApp.sendEmail('hr@company.com', '⚠ Low Leave Balance', leaveAlerts.join('\n'));
  }
  generateHRMonthlyReport(ss, data);
}

function generateHRMonthlyReport(ss, data) {
  const active = data.filter(r => r[7] === 'Active').length;
  const inactive = data.filter(r => r[7] !== 'Active').length;
  const deptCount = {};
  data.forEach(r => { deptCount[r[2]] = (deptCount[r[2]] || 0) + 1; });
  const avgSalary = data.reduce((s, r) => s + (Number(r[5]) || 0), 0) / (data.length || 1);

  MailApp.sendEmail({
    to: 'hr@company.com,management@company.com',
    subject: `HR Monthly Report - ${Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'MMMM yyyy')}`,
    htmlBody: `<h3>HR Report</h3>
      <p>Active: ${active} | Inactive: ${inactive}</p>
      <p>Avg Salary: ₹${avgSalary.toFixed(0)}</p>
      ${tableFromObj(deptCount)}`
  });
}

// ── FINANCE AUTOMATION ───────────────────────────────────────
function runFinanceAutomation() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('Finance');
  const data = sh.getDataRange().getValues().slice(1);

  const income = data.filter(r => r[2] === 'Income').reduce((s, r) => s + (Number(r[7]) || 0), 0);
  const expense = data.filter(r => r[2] === 'Expense').reduce((s, r) => s + (Number(r[7]) || 0), 0);
  const pending = data.filter(r => r[9] === 'Pending').length;

  const html = `<h3>Finance Daily Summary</h3>
    <table border="1" cellpadding="6" style="border-collapse:collapse">
      <tr><th>Metric</th><th>Value</th></tr>
      <tr><td>Total Income</td><td>₹${income.toLocaleString()}</td></tr>
      <tr><td>Total Expense</td><td>₹${expense.toLocaleString()}</td></tr>
      <tr><td>Net Balance</td><td style="color:${income-expense>0?'green':'red'}">₹${(income-expense).toLocaleString()}</td></tr>
      <tr><td>Pending Approvals</td><td>${pending}</td></tr>
    </table>`;

  MailApp.sendEmail({ to: 'finance@company.com,management@company.com', subject: 'Finance Daily Summary', htmlBody: html });
  if (pending > 10) MailApp.sendEmail('approver@company.com', '🔔 Finance: High Pending Count', `${pending} vouchers pending approval.`);
}

// ── SERVICE AUTOMATION ───────────────────────────────────────
function runServiceAutomation() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('Service');
  const data = sh.getDataRange().getValues().slice(1);
  const today = new Date();

  // SLA breach check: Critical > 1 day, High > 2 days, Medium > 3 days
  const slaBreach = [];
  const slaLimits = { Critical: 1, High: 2, Medium: 3, Low: 5 };

  data.forEach((row, i) => {
    if (['Resolved', 'Closed'].includes(row[6])) return;
    const created = new Date(row[1]);
    const days = Math.ceil((today - created) / 864e5);
    const limit = slaLimits[row[4]] || 5;
    if (days > limit) {
      slaBreach.push(`Ticket ${row[0]} | ${row[4]} | ${days} days | ${row[2]}`);
      sh.getRange(i + 2, 7).setBackground('#FFCDD2');
    }
  });

  if (slaBreach.length > 0) {
    MailApp.sendEmail('service@company.com,management@company.com', '🚨 SLA Breach Alert', slaBreach.join('\n'));
  }

  // Auto-escalate open critical tickets
  data.forEach((row, i) => {
    if (row[4] === 'Critical' && row[6] === 'Open') {
      sh.getRange(i + 2, 7).setValue('Escalated');
      MailApp.sendEmail('escalations@company.com', `🔴 Critical Ticket Escalated: ${row[0]}`, `Customer: ${row[2]}\nIssue: ${row[3]}`);
    }
  });
}

// ── PRODUCTION AUTOMATION ────────────────────────────────────
function runProductionAutomation() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('Production');
  const data = sh.getDataRange().getValues().slice(1);

  const batches = data.filter(r => r[0]);
  const avgEff = batches.reduce((s, r) => s + (Number(r[6]) || 0), 0) / (batches.length || 1);
  const totalDefects = batches.reduce((s, r) => s + (Number(r[5]) || 0), 0);
  const halted = batches.filter(r => r[9] === 'Halted').length;

  if (avgEff < 75) {
    MailApp.sendEmail('production@company.com,management@company.com',
      '⚠ Low Production Efficiency',
      `Average efficiency: ${avgEff.toFixed(1)}%\nTotal Defects: ${totalDefects}\nHalted Batches: ${halted}`);
  }

  // Highlight low efficiency rows
  batches.forEach((row, i) => {
    if (Number(row[6]) < 70) sh.getRange(i + 2, 7).setBackground('#FFCDD2');
    else if (Number(row[6]) < 85) sh.getRange(i + 2, 7).setBackground('#FFF9C4');
    else sh.getRange(i + 2, 7).setBackground('#C8E6C9');
  });
}

// ── PROCUREMENT AUTOMATION ───────────────────────────────────
function runProcurementChecks() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName('Inventory');
  const data = sh.getDataRange().getValues().slice(1);
  const reorderList = data.filter(r => Number(r[5]) <= Number(r[6]) && r[1]);

  if (reorderList.length === 0) return;
  const html = `<h3>Procurement Reorder List</h3>
    <table border="1" cellpadding="6" style="border-collapse:collapse">
      <tr style="background:#E65100;color:white"><th>SKU</th><th>Item</th><th>Current</th><th>Reorder Level</th></tr>
      ${reorderList.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td><td>${r[5]}</td><td>${r[6]}</td></tr>`).join('')}
    </table>`;
  MailApp.sendEmail({ to: 'procurement@company.com', subject: '📦 Reorder Required', htmlBody: html });
}

// ── Helpers ──────────────────────────────────────────────────
function groupBy(data, colIndex) {
  return data.reduce((acc, row) => {
    const key = row[colIndex] || 'Unknown';
    acc[key] = (acc[key] || 0) + 1;
    return acc;
  }, {});
}

function tableFromObj(obj) {
  return `<table border="1" cellpadding="5" style="border-collapse:collapse">
    ${Object.entries(obj).map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join('')}
  </table>`;
}
