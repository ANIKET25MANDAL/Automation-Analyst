' ============================================================
' EXCEL VBA - APPROVAL WORKFLOW SYSTEM
' Departments: All | Features: Approval, Protection, Validation
' ============================================================

Option Explicit

' ── Constants ────────────────────────────────────────────────
Private Const ADMIN_EMAIL As String = "admin@company.com"
Private Const APPROVER_EMAIL As String = "approver@company.com"
Private Const APPROVAL_SHEET As String = "Approvals"
Private Const LOG_SHEET As String = "AuditLog"

' ── Workbook Open ────────────────────────────────────────────
Private Sub Workbook_Open()
    Call SetupProtection
    Call AddApprovalMenu
    Call HighlightPendingRows
End Sub

' ── Sheet Change Handler ──────────────────────────────────────
Private Sub Worksheet_Change(ByVal Target As Range)
    If Target.Column <> 8 Then Exit Sub  ' Status column
    If Target.Worksheet.Name <> APPROVAL_SHEET Then Exit Sub
    On Error GoTo errHandler
    Call HandleStatusChange(Target)
    Call LogChange(Target)
    Exit Sub
errHandler:
    MsgBox "Error: " & Err.Description, vbCritical
End Sub

' ── Approval Status Handler ───────────────────────────────────
Public Sub HandleStatusChange(Target As Range)
    Dim ws As Worksheet
    Dim rowData() As Variant
    Dim newStatus As String
    Dim rowNum As Long

    Set ws = ThisWorkbook.Sheets(APPROVAL_SHEET)
    rowNum = Target.Row
    newStatus = Trim(Target.Value)
    rowData = ws.Range(ws.Cells(rowNum, 1), ws.Cells(rowNum, 11)).Value

    ' Timestamp
    ws.Cells(rowNum, 11).Value = Now()

    ' Color coding
    Select Case newStatus
        Case "Approved": Target.Interior.Color = RGB(200, 230, 201)
        Case "Rejected": Target.Interior.Color = RGB(255, 205, 210)
        Case "Pending":  Target.Interior.Color = RGB(255, 249, 196)
        Case "Under Review": Target.Interior.Color = RGB(187, 222, 251)
    End Select

    ' Notify via Outlook
    Call SendApprovalEmail(rowData, newStatus)
End Sub

' ── Email Notification ───────────────────────────────────────
Public Sub SendApprovalEmail(rowData As Variant, status As String)
    On Error GoTo errSkip
    Dim olApp As Object
    Dim olMail As Object
    Set olApp = CreateObject("Outlook.Application")
    Set olMail = olApp.CreateItem(0)
    With olMail
        .To = APPROVER_EMAIL
        .CC = ADMIN_EMAIL
        .Subject = "Approval " & status & ": " & rowData(1, 5)
        .HTMLBody = "<h3>Approval Update</h3>" & _
            "<table border='1' cellpadding='6'>" & _
            "<tr><th>Field</th><th>Value</th></tr>" & _
            "<tr><td>Request ID</td><td>" & rowData(1, 1) & "</td></tr>" & _
            "<tr><td>Requester</td><td>" & rowData(1, 3) & "</td></tr>" & _
            "<tr><td>Department</td><td>" & rowData(1, 4) & "</td></tr>" & _
            "<tr><td>Type</td><td>" & rowData(1, 5) & "</td></tr>" & _
            "<tr><td>Amount</td><td>" & rowData(1, 6) & "</td></tr>" & _
            "<tr><td>Status</td><td><b>" & status & "</b></td></tr>" & _
            "</table>"
        .Send
    End With
    Exit Sub
errSkip:
    Debug.Print "Outlook not available. Email not sent."
End Sub

' ── Sheet Protection ─────────────────────────────────────────
Public Sub SetupProtection()
    Dim ws As Worksheet
    Dim pwd As String
    pwd = "Admin@123"
    For Each ws In ThisWorkbook.Worksheets
        ws.Unprotect pwd
        ws.Rows(1).Locked = True          ' Lock header row
        ws.Columns("A").Locked = True     ' Lock ID column
        ws.Protect Password:=pwd, _
            UserInterfaceOnly:=True, _
            AllowFormattingCells:=True, _
            AllowFiltering:=True, _
            AllowSorting:=True
    Next ws
End Sub

Public Sub UnprotectForAdmin()
    Dim pwd As String
    Dim ws As Worksheet
    pwd = InputBox("Enter admin password:", "Unprotect Sheets")
    If pwd = "Admin@123" Then
        For Each ws In ThisWorkbook.Worksheets
            ws.Unprotect pwd
        Next ws
        MsgBox "All sheets unprotected.", vbInformation
    Else
        MsgBox "Incorrect password.", vbCritical
    End If
End Sub

' ── Data Validation Setup ─────────────────────────────────────
Public Sub SetupAllValidations()
    Call SetupSalesValidation
    Call SetupInventoryValidation
    Call SetupFinanceValidation
    MsgBox "All validations applied.", vbInformation
End Sub

Public Sub SetupSalesValidation()
    Dim ws As Worksheet
    On Error Resume Next
    Set ws = ThisWorkbook.Sheets("Sales")
    If ws Is Nothing Then Exit Sub
    On Error GoTo 0

    ' Status dropdown
    With ws.Range("I2:I1000").Validation
        .Delete
        .Add Type:=xlValidateList, Formula1:="Pending,Approved,Rejected,Under Review"
        .IgnoreBlank = True
        .ShowErrorMessage = True
        .ErrorTitle = "Invalid Status"
        .ErrorMessage = "Select a valid status from the list."
    End With

    ' Qty must be > 0
    With ws.Range("F2:F1000").Validation
        .Delete
        .Add Type:=xlValidateWholeNumber, Operator:=xlGreater, Formula1:="0"
        .ErrorTitle = "Invalid Quantity"
        .ErrorMessage = "Quantity must be a positive number."
    End With

    ' Date validation
    With ws.Range("A2:A1000").Validation
        .Delete
        .Add Type:=xlValidateDate, Operator:=xlLessEqual, Formula1:="=TODAY()"
        .ErrorTitle = "Invalid Date"
        .ErrorMessage = "Date cannot be in the future."
    End With
End Sub

Public Sub SetupInventoryValidation()
    Dim ws As Worksheet
    On Error Resume Next
    Set ws = ThisWorkbook.Sheets("Inventory")
    If ws Is Nothing Then Exit Sub
    On Error GoTo 0

    With ws.Range("D2:G1000").Validation
        .Delete
        .Add Type:=xlValidateDecimal, Operator:=xlGreaterEqual, Formula1:="0"
        .ErrorTitle = "Invalid Number"
        .ErrorMessage = "Stock values must be zero or positive."
    End With
End Sub

Public Sub SetupFinanceValidation()
    Dim ws As Worksheet
    On Error Resume Next
    Set ws = ThisWorkbook.Sheets("Finance")
    If ws Is Nothing Then Exit Sub
    On Error GoTo 0

    With ws.Range("F2:F1000").Validation
        .Delete
        .Add Type:=xlValidateDecimal, Operator:=xlGreater, Formula1:="0"
        .ErrorTitle = "Invalid Amount"
        .ErrorMessage = "Amount must be a positive value."
    End With
End Sub

' ── Audit Log ────────────────────────────────────────────────
Public Sub LogChange(Target As Range)
    Dim logWs As Worksheet
    Dim lastRow As Long
    On Error Resume Next
    Set logWs = ThisWorkbook.Sheets(LOG_SHEET)
    If logWs Is Nothing Then
        Set logWs = ThisWorkbook.Sheets.Add
        logWs.Name = LOG_SHEET
        logWs.Range("A1:G1").Value = Array("Timestamp", "User", "Sheet", "Cell", "Old Value", "New Value", "Action")
    End If
    On Error GoTo 0
    lastRow = logWs.Cells(logWs.Rows.Count, 1).End(xlUp).Row + 1
    logWs.Cells(lastRow, 1).Value = Now()
    logWs.Cells(lastRow, 2).Value = Environ("USERNAME")
    logWs.Cells(lastRow, 3).Value = Target.Worksheet.Name
    logWs.Cells(lastRow, 4).Value = Target.Address
    logWs.Cells(lastRow, 5).Value = Target.Value
    logWs.Cells(lastRow, 6).Value = ""
    logWs.Cells(lastRow, 7).Value = "EDIT"
End Sub

' ── Highlight Pending Rows ────────────────────────────────────
Public Sub HighlightPendingRows()
    Dim ws As Worksheet
    Dim lastRow As Long
    Dim r As Long
    On Error Resume Next
    Set ws = ThisWorkbook.Sheets(APPROVAL_SHEET)
    If ws Is Nothing Then Exit Sub
    On Error GoTo 0
    lastRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    For r = 2 To lastRow
        Select Case Trim(ws.Cells(r, 8).Value)
            Case "Pending": ws.Rows(r).Interior.Color = RGB(255, 249, 196)
            Case "Approved": ws.Rows(r).Interior.Color = RGB(200, 230, 201)
            Case "Rejected": ws.Rows(r).Interior.Color = RGB(255, 205, 210)
            Case Else: ws.Rows(r).Interior.ColorIndex = xlNone
        End Select
    Next r
End Sub

' ── Custom Ribbon Menu ────────────────────────────────────────
Public Sub AddApprovalMenu()
    ' Note: Full ribbon customization requires CustomUI XML in the workbook
    ' This adds a legacy menu as fallback
    On Error Resume Next
    Application.CommandBars("Worksheet Menu Bar").Controls.Add(Type:=msoControlPopup).Caption = "Automation"
End Sub

' ── MIS Report Generator ──────────────────────────────────────
Public Sub GenerateMISReport()
    Dim wsReport As Worksheet
    Dim wb As Workbook
    Set wb = ThisWorkbook

    On Error Resume Next
    Application.DisplayAlerts = False
    wb.Sheets("MIS_Report").Delete
    Application.DisplayAlerts = True
    On Error GoTo 0

    Set wsReport = wb.Sheets.Add(After:=wb.Sheets(wb.Sheets.Count))
    wsReport.Name = "MIS_Report"

    ' Title
    With wsReport.Range("A1:F1")
        .Merge
        .Value = "MIS Daily Report - " & Format(Now(), "DD-MMM-YYYY")
        .Font.Bold = True: .Font.Size = 14
        .Interior.Color = RGB(21, 101, 192)
        .Font.Color = RGB(255, 255, 255)
        .HorizontalAlignment = xlCenter
    End With

    ' Section headers and data
    Dim sections() As String
    sections = Split("Sales,HR,Finance,Inventory,Service,Production", ",")
    Dim row As Long: row = 3

    Dim sec As Variant
    For Each sec In sections
        On Error Resume Next
        Dim ws As Worksheet
        Set ws = wb.Sheets(sec)
        If Not ws Is Nothing Then
            Dim cnt As Long
            cnt = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row - 1
            wsReport.Cells(row, 1).Value = sec
            wsReport.Cells(row, 2).Value = cnt & " Records"
            wsReport.Cells(row, 1).Font.Bold = True
            row = row + 1
        End If
        On Error GoTo 0
    Next sec

    wsReport.Columns("A:F").AutoFit
    MsgBox "MIS Report generated in 'MIS_Report' sheet.", vbInformation
End Sub

' ── Error Handling Demo ───────────────────────────────────────
Public Sub SafeOperation(sheetName As String)
    On Error GoTo errHandler
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Sheets(sheetName)
    ' ... operations
    Exit Sub
errHandler:
    Select Case Err.Number
        Case 9: MsgBox "Sheet '" & sheetName & "' not found.", vbExclamation
        Case Else: MsgBox "Error " & Err.Number & ": " & Err.Description, vbCritical
    End Select
End Sub
