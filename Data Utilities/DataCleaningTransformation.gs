// ============================================================
// DATA CLEANING, TRANSFORMATION & ANALYSIS UTILITIES
// ============================================================

// ── Cleaning ─────────────────────────────────────────────────
function cleanSheetData(sheetName) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(sheetName);
  const range = sh.getDataRange();
  const data = range.getValues();
  const cleaned = data.map((row, ri) => {
    if (ri === 0) return row; // skip header
    return row.map(cell => {
      if (typeof cell === 'string') return cell.trim().replace(/\s+/g, ' ');
      return cell;
    });
  });
  range.setValues(cleaned);
}

function cleanAllSheets() {
  const sheets = ['Sales', 'HR', 'Finance', 'Inventory', 'Service', 'Production'];
  sheets.forEach(cleanSheetData);
  SpreadsheetApp.getUi().alert('✅ All sheets cleaned.');
}

function removeDuplicates(sheetName, keyColumn) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(sheetName);
  const data = sh.getDataRange().getValues();
  const seen = new Set();
  const dupes = [];
  for (let r = data.length - 1; r >= 1; r--) {
    const key = String(data[r][keyColumn - 1]).trim().toLowerCase();
    if (seen.has(key)) {
      sh.deleteRow(r + 1);
      dupes.push(r + 1);
    } else {
      seen.add(key);
    }
  }
  Logger.log(`Removed ${dupes.length} duplicates from ${sheetName}`);
  return dupes.length;
}

function standardizeDates(sheetName, dateColumns) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(sheetName);
  const data = sh.getDataRange().getValues();
  const tz = Session.getScriptTimeZone();
  dateColumns.forEach(col => {
    for (let r = 1; r < data.length; r++) {
      const raw = data[r][col - 1];
      if (!raw) continue;
      const parsed = new Date(raw);
      if (!isNaN(parsed)) {
        sh.getRange(r + 1, col).setValue(Utilities.formatDate(parsed, tz, 'dd-MMM-yyyy'));
      }
    }
  });
}

function normalizeTextColumns(sheetName, columns, mode) {
  // mode: 'upper' | 'lower' | 'title'
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(sheetName);
  const data = sh.getDataRange().getValues();
  columns.forEach(col => {
    for (let r = 1; r < data.length; r++) {
      let val = String(data[r][col - 1] || '');
      if (mode === 'upper') val = val.toUpperCase();
      else if (mode === 'lower') val = val.toLowerCase();
      else val = val.replace(/\w\S*/g, w => w[0].toUpperCase() + w.slice(1).toLowerCase());
      sh.getRange(r + 1, col).setValue(val);
    }
  });
}

// ── Transformation ───────────────────────────────────────────
function transposeDataToReport(sourceSheet, destSheet) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const src = ss.getSheetByName(sourceSheet);
  const dst = getOrCreateSheetLocal(ss, destSheet);
  const data = src.getDataRange().getValues();
  dst.clearContents();
  const transposed = data[0].map((_, ci) => data.map(row => row[ci]));
  dst.getRange(1, 1, transposed.length, transposed[0].length).setValues(transposed);
}

function pivotSummary(sheetName, groupCol, valueCol) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(sheetName);
  const data = sh.getDataRange().getValues().slice(1);
  const summary = {};
  data.forEach(row => {
    const key = row[groupCol - 1] || 'Unknown';
    summary[key] = (summary[key] || 0) + (Number(row[valueCol - 1]) || 0);
  });
  return Object.entries(summary).map(([k, v]) => [k, v]).sort((a, b) => b[1] - a[1]);
}

function writePivotToSheet(pivotData, destSheetName, headers) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = getOrCreateSheetLocal(ss, destSheetName);
  sh.clearContents();
  sh.getRange(1, 1, 1, headers.length).setValues([headers]).setFontWeight('bold').setBackground('#37474F').setFontColor('white');
  if (pivotData.length > 0) sh.getRange(2, 1, pivotData.length, pivotData[0].length).setValues(pivotData);
}

function generateMonthlyPivots() {
  writePivotToSheet(pivotSummary('Sales', 3, 8), 'PivotSalesByRegion', ['Region', 'Total Revenue']);
  writePivotToSheet(pivotSummary('Sales', 2, 8), 'PivotSalesByRep', ['Sales Rep', 'Total Revenue']);
  writePivotToSheet(pivotSummary('Service', 4, 1), 'PivotTicketsByType', ['Issue Type', 'Count']);
  writePivotToSheet(pivotSummary('Finance', 3, 8), 'PivotFinanceByType', ['Transaction Type', 'Net Amount']);
}

// ── Data Analysis ────────────────────────────────────────────
function describeColumn(sheetName, colIndex) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const data = ss.getSheetByName(sheetName)?.getDataRange().getValues().slice(1) || [];
  const nums = data.map(r => Number(r[colIndex - 1])).filter(v => !isNaN(v) && v !== 0);
  if (!nums.length) return null;
  nums.sort((a, b) => a - b);
  const sum = nums.reduce((a, b) => a + b, 0);
  const mean = sum / nums.length;
  const variance = nums.reduce((s, v) => s + Math.pow(v - mean, 2), 0) / nums.length;
  return {
    count: nums.length, sum, mean: mean.toFixed(2),
    min: nums[0], max: nums[nums.length - 1],
    median: nums[Math.floor(nums.length / 2)],
    stdDev: Math.sqrt(variance).toFixed(2)
  };
}

function detectOutliers(sheetName, colIndex) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sh = ss.getSheetByName(sheetName);
  const data = sh.getDataRange().getValues().slice(1);
  const nums = data.map(r => Number(r[colIndex - 1]));
  const valid = nums.filter(v => !isNaN(v));
  const mean = valid.reduce((a, b) => a + b, 0) / valid.length;
  const std = Math.sqrt(valid.reduce((s, v) => s + Math.pow(v - mean, 2), 0) / valid.length);
  const outlierRows = [];
  nums.forEach((v, i) => {
    if (!isNaN(v) && Math.abs(v - mean) > 3 * std) {
      sh.getRange(i + 2, colIndex).setBackground('#FF8A65');
      outlierRows.push({ row: i + 2, value: v });
    }
  });
  return outlierRows;
}

function runFullDataAudit() {
  const report = [];
  const sheetConfigs = [
    { name: 'Sales', numCols: [6, 7, 8], dateCols: [1] },
    { name: 'Finance', numCols: [6, 7, 8], dateCols: [1] },
    { name: 'Inventory', numCols: [4, 5, 6, 8, 9], dateCols: [] },
    { name: 'HR', numCols: [6, 7], dateCols: [5, 9] }
  ];

  sheetConfigs.forEach(config => {
    config.numCols.forEach(col => {
      const outliers = detectOutliers(config.name, col);
      if (outliers.length) report.push(`${config.name} Col${col}: ${outliers.length} outliers`);
    });
    const dupes = removeDuplicates(config.name, 1);
    if (dupes) report.push(`${config.name}: ${dupes} duplicates removed`);
  });

  if (report.length) {
    MailApp.sendEmail('admin@company.com', '🔍 Data Audit Report', report.join('\n'));
  }
  Logger.log('Audit complete: ' + report.join('; '));
}

// ── Helpers ──────────────────────────────────────────────────
function getOrCreateSheetLocal(ss, name) {
  return ss.getSheetByName(name) || ss.insertSheet(name);
}
