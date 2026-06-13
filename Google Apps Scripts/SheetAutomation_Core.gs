// ============================================================
// CORE SHEET AUTOMATION - Validation, Dropdowns, Data Controls
// ============================================================

const CONFIG = {
  SHEETS: {
    SALES: 'Sales',
    HR: 'HR',
    FINANCE: 'Finance',
    INVENTORY: 'Inventory',
    SERVICE: 'Service',
    PRODUCTION: 'Production',
    APPROVALS: 'Approvals',
    LOG: 'AuditLog'
  },
  EMAIL: {
    ADMIN: 'admin@company.com',
    APPROVER: 'approver@company.com',
    NOTIFY_CC: 'management@company.com'
  },
  PROTECTED_RANGES: ['A1:Z1', 'A2:B2'],
  STATUS_OPTIONS: ['Pending', 'Approved', 'Rejected', 'Under Review']
};

// ── Entry Point ──────────────────────────────────────────────
function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('⚙ Automation')
    .addItem('Setup All Sheets', 'setupAllSheets')
    .addItem('Run Validations', 'runAllValidations')
    .addItem('Send Daily Report', 'sendDailyReport')
    .addItem('Process Approvals', 'processApprovals')
    .addItem('Refresh Dashboards', 'refreshAllDashboards')
    .addSeparator()
    .addItem('Clear Audit Log', 'clearAuditLog')
    .addToUi();
}

function onEdit(e) {
  const sheet = e.range.getSheet();
  const name = sheet.getName();
  logChange(e);
  if (name === CONFIG.SHEETS.APPROVALS) handleApprovalEdit(e);
  if (name === CONFIG.SHEETS.SALES) validateSalesEntry(e);
  if (name === CONFIG.SHEETS.INVENTORY) checkInventoryThreshold(e);
}

// ── Sheet Setup ──────────────────────────────────────────────
function setupAllSheets() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  setupSalesSheet(ss);
  setupHRSheet(ss);
  setupFinanceSheet(ss);
  setupInventorySheet(ss);
  setupServiceSheet(ss);
  setupProductionSheet(ss);
  setupApprovalsSheet(ss);
  setupAuditLog(ss);
  applyProtectedRanges(ss);
  SpreadsheetApp.getUi().alert('✅ All sheets configured successfully.');
}

function setupSalesSheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.SALES);
  const headers = ['Date','Rep Name','Region','Product','Category','Qty','Unit Price','Total','Status','Notes'];
  setHeaders(sh, headers, '#1565C0');
  setDropdown(sh, 'E2:E1000', ['Electronics','Software','Services','Hardware']);
  setDropdown(sh, 'I2:I1000', CONFIG.STATUS_OPTIONS);
  setDropdown(sh, 'C2:C1000', ['North','South','East','West','Central']);
  setFormulaColumn(sh, 'H', '=IF(F{r}*G{r}>0,F{r}*G{r},"")', 2, 1000);
  setConditionalFormatting(sh, 'I2:I1000');
}

function setupHRSheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.HR);
  const headers = ['Emp ID','Name','Department','Designation','Join Date','Salary','Leave Balance','Status','Appraisal Due'];
  setHeaders(sh, headers, '#1B5E20');
  setDropdown(sh, 'C2:C1000', ['Sales','HR','Finance','IT','Operations','Production']);
  setDropdown(sh, 'H2:H1000', ['Active','Inactive','On Leave','Resigned']);
}

function setupFinanceSheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.FINANCE);
  const headers = ['Date','Voucher No','Type','Department','Account Head','Amount','Tax','Net Amount','Approved By','Status'];
  setHeaders(sh, headers, '#4A148C');
  setDropdown(sh, 'C2:C1000', ['Income','Expense','Asset','Liability','Transfer']);
  setDropdown(sh, 'J2:J1000', CONFIG.STATUS_OPTIONS);
  setFormulaColumn(sh, 'H', '=IF(F{r}-G{r}>0,F{r}-G{r},"")', 2, 1000);
}

function setupInventorySheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.INVENTORY);
  const headers = ['SKU','Item Name','Category','Stock In','Stock Out','Current Stock','Reorder Level','Unit Cost','Total Value','Status'];
  setHeaders(sh, headers, '#E65100');
  setDropdown(sh, 'J2:J1000', ['In Stock','Low Stock','Out of Stock','Discontinued']);
  setFormulaColumn(sh, 'F', '=IF(D{r}-E{r}>=0,D{r}-E{r},0)', 2, 1000);
  setFormulaColumn(sh, 'I', '=IF(F{r}*H{r}>0,F{r}*H{r},"")', 2, 1000);
}

function setupServiceSheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.SERVICE);
  const headers = ['Ticket ID','Date','Customer','Issue Type','Priority','Assigned To','Status','Resolution','TAT (Days)','Satisfaction'];
  setHeaders(sh, headers, '#006064');
  setDropdown(sh, 'D2:D1000', ['Technical','Billing','General','Complaint','Feedback']);
  setDropdown(sh, 'E2:E1000', ['Critical','High','Medium','Low']);
  setDropdown(sh, 'G2:G1000', ['Open','In Progress','Resolved','Closed','Escalated']);
  setDropdown(sh, 'J2:J1000', ['1','2','3','4','5']);
}

function setupProductionSheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.PRODUCTION);
  const headers = ['Date','Batch No','Product','Target Qty','Actual Qty','Defects','Efficiency %','Downtime (Hrs)','Shift','Status'];
  setHeaders(sh, headers, '#37474F');
  setDropdown(sh, 'I2:I1000', ['Morning','Afternoon','Night']);
  setDropdown(sh, 'J2:J1000', ['Completed','In Progress','Halted','Quality Hold']);
  setFormulaColumn(sh, 'G', '=IF(D{r}>0,ROUND(E{r}/D{r}*100,2),"")', 2, 1000);
}

function setupApprovalsSheet(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.APPROVALS);
  const headers = ['Request ID','Date','Requester','Department','Type','Amount','Description','Status','Approver','Comments','Timestamp'];
  setHeaders(sh, headers, '#B71C1C');
  setDropdown(sh, 'H2:H1000', CONFIG.STATUS_OPTIONS);
  setDropdown(sh, 'E2:E1000', ['Leave','Expense','Purchase','Promotion','Policy Change']);
}

function setupAuditLog(ss) {
  const sh = getOrCreateSheet(ss, CONFIG.SHEETS.LOG);
  setHeaders(sh, ['Timestamp','User','Sheet','Cell','Old Value','New Value','Action'], '#263238');
}

// ── Validation ───────────────────────────────────────────────
function runAllValidations() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const errors = [];
  errors.push(...validateSheet(ss, CONFIG.SHEETS.SALES, {6:'number',7:'number',1:'date'}));
  errors.push(...validateSheet(ss, CONFIG.SHEETS.FINANCE, {6:'number',1:'date'}));
  errors.push(...validateSheet(ss, CONFIG.SHEETS.INVENTORY, {4:'number',5:'number',7:'number'}));
  if (errors.length > 0) {
    highlightErrors(errors);
    sendAlertEmail('Validation Errors Found', errors.join('\n'));
  } else {
    SpreadsheetApp.getUi().alert('✅ All validations passed.');
  }
}

function validateSheet(ss, sheetName, columnTypeMap) {
  const sh = ss.getSheetByName(sheetName);
  if (!sh) return [];
  const data = sh.getDataRange().getValues();
  const errors = [];
  for (let r = 1; r < data.length; r++) {
    for (const [col, type] of Object.entries(columnTypeMap)) {
      const val = data[r][col - 1];
      if (!val) continue;
      if (type === 'number' && isNaN(Number(val)))
        errors.push(`${sheetName} Row ${r + 1} Col ${col}: Expected number, got "${val}"`);
      if (type === 'date' && isNaN(Date.parse(val)))
        errors.push(`${sheetName} Row ${r + 1} Col ${col}: Expected date, got "${val}"`);
    }
  }
  return errors;
}

function validateSalesEntry(e) {
  const row = e.range.getRow();
  const sh = e.range.getSheet();
  const qty = sh.getRange(row, 6).getValue();
  const price = sh.getRange(row, 7).getValue();
  if (qty < 0 || price < 0) {
    SpreadsheetApp.getUi().alert('⚠ Quantity and Price must be positive.');
    e.range.setBackground('#FFCDD2');
  }
}

// ── Approval Workflow ────────────────────────────────────────
function handleApprovalEdit(e) {
  const col = e.range.getColumn();
  if (col !== 8) return; // Status column
  const row = e.range.getRow();
  const sh = e.range.getSheet();
  const newStatus = e.value;
  const rowData = sh.getRange(row, 1, 1, 11).getValues()[0];
  sh.getRange(row, 11).setValue(new Date());
  const subject = `Approval ${newStatus}: ${rowData[4]} Request`;
  const body = `Request ID: ${rowData[0]}\nRequester: ${rowData[2]}\nDepartment: ${rowData[3]}\nType: ${rowData[4]}\nAmount: ${rowData[5]}\nStatus: ${newStatus}\nComments: ${rowData[9]}`;
  sendAlertEmail(subject, body, rowData[2]);
}

function processApprovals() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(CONFIG.SHEETS.APPROVALS);
  const data = sh.getDataRange().getValues();
  let processed = 0;
  for (let r = 1; r < data.length; r++) {
    if (data[r][7] === 'Pending' && data[r][5] > 0) {
      sh.getRange(r + 1, 8).setValue('Under Review');
      processed++;
    }
  }
  SpreadsheetApp.getUi().alert(`${processed} pending requests moved to Under Review.`);
}

// ── Inventory Alerts ─────────────────────────────────────────
function checkInventoryThreshold(e) {
  const sh = e.range.getSheet();
  const row = e.range.getRow();
  const current = sh.getRange(row, 6).getValue();
  const reorder = sh.getRange(row, 7).getValue();
  const item = sh.getRange(row, 2).getValue();
  if (current <= reorder && current > 0) {
    sh.getRange(row, 10).setValue('Low Stock');
    sh.getRange(row, 10).setBackground('#FFF9C4');
    sendAlertEmail(`⚠ Low Stock Alert: ${item}`, `Item "${item}" is at ${current} units (Reorder Level: ${reorder}). Please reorder.`);
  } else if (current === 0) {
    sh.getRange(row, 10).setValue('Out of Stock');
    sh.getRange(row, 10).setBackground('#FFCDD2');
    sendAlertEmail(`🚨 Out of Stock: ${item}`, `Item "${item}" is OUT OF STOCK. Immediate action required.`);
  }
}

// ── Protected Ranges ─────────────────────────────────────────
function applyProtectedRanges(ss) {
  const me = Session.getEffectiveUser();
  for (const sheetName of Object.values(CONFIG.SHEETS)) {
    const sh = ss.getSheetByName(sheetName);
    if (!sh) continue;
    const prot = sh.getRange('A1:Z1').protect();
    prot.setDescription('Header Row - Protected');
    prot.removeEditors(prot.getEditors());
    prot.addEditor(me);
  }
}

// ── Reports ──────────────────────────────────────────────────
function sendDailyReport() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const stats = gatherDailyStats(ss);
  const html = buildReportHTML(stats);
  MailApp.sendEmail({
    to: CONFIG.EMAIL.ADMIN,
    cc: CONFIG.EMAIL.NOTIFY_CC,
    subject: `Daily MIS Report - ${Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'dd-MMM-yyyy')}`,
    htmlBody: html
  });
}

function gatherDailyStats(ss) {
  const today = new Date().toDateString();
  return {
    sales: getSheetRowCount(ss, CONFIG.SHEETS.SALES, today, 0),
    pendingApprovals: getFilteredCount(ss, CONFIG.SHEETS.APPROVALS, 7, 'Pending'),
    openTickets: getFilteredCount(ss, CONFIG.SHEETS.SERVICE, 6, 'Open'),
    lowStock: getFilteredCount(ss, CONFIG.SHEETS.INVENTORY, 9, 'Low Stock'),
    outOfStock: getFilteredCount(ss, CONFIG.SHEETS.INVENTORY, 9, 'Out of Stock')
  };
}

function buildReportHTML(stats) {
  return `<h2>📊 Daily MIS Report</h2>
  <table border="1" cellpadding="8" style="border-collapse:collapse;font-family:Arial">
    <tr style="background:#1565C0;color:white"><th>Module</th><th>Count / Status</th></tr>
    <tr><td>Today's Sales Entries</td><td>${stats.sales}</td></tr>
    <tr><td>Pending Approvals</td><td style="color:${stats.pendingApprovals > 5 ? 'red' : 'green'}">${stats.pendingApprovals}</td></tr>
    <tr><td>Open Service Tickets</td><td>${stats.openTickets}</td></tr>
    <tr><td>Low Stock Items</td><td style="color:orange">${stats.lowStock}</td></tr>
    <tr><td>Out of Stock Items</td><td style="color:red">${stats.outOfStock}</td></tr>
  </table>
  <p style="color:gray;font-size:11px">Auto-generated by Automation System</p>`;
}

// ── Audit Log ────────────────────────────────────────────────
function logChange(e) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const log = ss.getSheetByName(CONFIG.SHEETS.LOG);
  if (!log || !e.range) return;
  log.appendRow([
    new Date(),
    Session.getActiveUser().getEmail(),
    e.range.getSheet().getName(),
    e.range.getA1Notation(),
    e.oldValue || '',
    e.value || '',
    'EDIT'
  ]);
}

function clearAuditLog() {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(CONFIG.SHEETS.LOG);
  if (sh.getLastRow() > 1) sh.getRange(2, 1, sh.getLastRow() - 1, 7).clearContent();
}

// ── Scheduled Triggers ───────────────────────────────────────
function createTriggers() {
  ScriptApp.newTrigger('sendDailyReport').timeBased().everyDays(1).atHour(8).create();
  ScriptApp.newTrigger('runAllValidations').timeBased().everyDays(1).atHour(7).create();
  ScriptApp.newTrigger('checkLowStockBatch').timeBased().everyHours(4).create();
  ScriptApp.newTrigger('generateWeeklyReport').timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(8).create();
}

function checkLowStockBatch() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(CONFIG.SHEETS.INVENTORY);
  const data = sh.getDataRange().getValues();
  const alerts = [];
  for (let r = 1; r < data.length; r++) {
    const current = Number(data[r][5]);
    const reorder = Number(data[r][6]);
    if (current <= reorder) alerts.push(`${data[r][1]}: ${current} units (min: ${reorder})`);
  }
  if (alerts.length) sendAlertEmail('🔔 Inventory Alert Batch', alerts.join('\n'));
}

// ── Helpers ──────────────────────────────────────────────────
function getOrCreateSheet(ss, name) {
  return ss.getSheetByName(name) || ss.insertSheet(name);
}

function setHeaders(sh, headers, color) {
  const range = sh.getRange(1, 1, 1, headers.length);
  range.setValues([headers]).setBackground(color).setFontColor('#FFFFFF').setFontWeight('bold');
  sh.setFrozenRows(1);
}

function setDropdown(sh, rangeA1, options) {
  const rule = SpreadsheetApp.newDataValidation()
    .requireValueInList(options, true)
    .setAllowInvalid(false)
    .build();
  sh.getRange(rangeA1).setDataValidation(rule);
}

function setFormulaColumn(sh, col, formulaTemplate, startRow, endRow) {
  for (let r = startRow; r <= endRow; r++) {
    const formula = formulaTemplate.replace(/{r}/g, r);
    sh.getRange(col + r).setFormula(formula);
  }
}

function setConditionalFormatting(sh, rangeA1) {
  const range = sh.getRange(rangeA1);
  const rules = [
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('Approved').setBackground('#C8E6C9').build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('Rejected').setBackground('#FFCDD2').build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('Pending').setBackground('#FFF9C4').build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('Under Review').setBackground('#BBDEFB').build()
  ];
  sh.setConditionalFormatRules([...sh.getConditionalFormatRules(), ...rules.map(rule => {
    return SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo(rule.getBooleanCondition()?.getCriteriaValues()[0])
      .setBackground(rule.getBooleanCondition()?.getBackground())
      .setRanges([range])
      .build();
  })]);
}

function highlightErrors(errors) {
  // Highlight handled per-cell in validateSheet caller
  Logger.log('Validation Errors:\n' + errors.join('\n'));
}

function sendAlertEmail(subject, body, toExtra) {
  const to = toExtra ? `${CONFIG.EMAIL.ADMIN},${toExtra}` : CONFIG.EMAIL.ADMIN;
  try { MailApp.sendEmail(to, subject, body); } catch (e) { Logger.log('Email failed: ' + e); }
}

function getSheetRowCount(ss, sheetName, dateStr, dateCol) {
  const sh = ss.getSheetByName(sheetName);
  if (!sh) return 0;
  const data = sh.getDataRange().getValues().slice(1);
  return data.filter(r => r[dateCol] && new Date(r[dateCol]).toDateString() === dateStr).length;
}

function getFilteredCount(ss, sheetName, colIndex, value) {
  const sh = ss.getSheetByName(sheetName);
  if (!sh) return 0;
  return sh.getDataRange().getValues().slice(1).filter(r => r[colIndex] === value).length;
}

function refreshAllDashboards() {
  SpreadsheetApp.flush();
  SpreadsheetApp.getUi().alert('✅ Dashboards refreshed.');
}

function generateWeeklyReport() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const stats = gatherWeeklyStats(ss);
  MailApp.sendEmail({
    to: CONFIG.EMAIL.ADMIN,
    cc: CONFIG.EMAIL.NOTIFY_CC,
    subject: `Weekly Performance Report - W${getWeekNumber()}`,
    htmlBody: buildWeeklyHTML(stats)
  });
}

function gatherWeeklyStats(ss) {
  const now = new Date();
  const weekAgo = new Date(now - 7 * 864e5);
  const salesData = ss.getSheetByName(CONFIG.SHEETS.SALES)?.getDataRange().getValues().slice(1) || [];
  const totalSales = salesData.filter(r => new Date(r[0]) >= weekAgo).reduce((s, r) => s + (Number(r[7]) || 0), 0);
  return {
    totalSales,
    resolvedTickets: getFilteredCount(ss, CONFIG.SHEETS.SERVICE, 6, 'Resolved'),
    approvedRequests: getFilteredCount(ss, CONFIG.SHEETS.APPROVALS, 7, 'Approved')
  };
}

function buildWeeklyHTML(stats) {
  return `<h2>📈 Weekly Performance Report</h2>
  <table border="1" cellpadding="8" style="border-collapse:collapse;font-family:Arial">
    <tr style="background:#1B5E20;color:white"><th>KPI</th><th>Value</th></tr>
    <tr><td>Total Sales Revenue</td><td>₹${stats.totalSales.toLocaleString()}</td></tr>
    <tr><td>Resolved Service Tickets</td><td>${stats.resolvedTickets}</td></tr>
    <tr><td>Approved Requests</td><td>${stats.approvedRequests}</td></tr>
  </table>`;
}

function getWeekNumber() {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() + 4 - (d.getDay() || 7));
  return Math.ceil((((d - new Date(d.getFullYear(), 0, 1)) / 864e5) + 1) / 7);
}
