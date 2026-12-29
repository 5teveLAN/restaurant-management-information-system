# ERD-01 組織人員排班

組織、人員與排班模組的實體關聯圖（來源：report.md 3-4-2，對應 Thing 表 D001–D018）。

```mermaid
erDiagram
direction LR

D001[HeadOffice] {
  bigint headOfficeId PK "總店ID"
  varchar headOfficeName "總店名稱"
}

D002[Branch] {
  bigint branchId PK "分店ID"
  varchar branchName "分店名稱"
  varchar branchAddress "分店地址"
  varchar contactPhone "聯絡電話"
  varchar businessStatus "營業狀態"
}

D003[Employee] {
  bigint employeeId PK "員工ID"
  bigint branchId FK "分店ID"
  varchar name "姓名"
  varchar contactInfo "聯絡方式"
  date hiredAt "到職日期"
  varchar employmentStatus "在職狀態"
}

D004[Role] {
  bigint roleId PK "角色ID"
  varchar roleName "角色名稱"
  text permissionScope "權限範圍"
}

D005[EmployeeRole] {
  bigint employeeId PK "員工ID"
  bigint roleId PK "角色ID"
  bigint branchId FK "分店ID"
  date effectiveDate "生效日期"
  date expiryDate "失效日期"
}

D006[PayrollRule] {
  bigint payrollRuleId PK "薪資規則ID"
  varchar position "職位"
  numrange salaryRange "薪資級距"
  numeric hourlyRate "時薪標準"
  date effectiveDate "生效日期"
  date expiryDate "失效日期"
}

D007[PayrollRecord] {
  bigint payrollRecordId PK "薪資紀錄ID"
  bigint employeeId FK "員工ID"
  daterange settlementPeriod "結算期間"
  numeric hoursWorked "工時"
  numeric calculatedAmount "計算金額"
  varchar issuanceStatus "核發狀態"
  timestamptz issuedAt "核發時間"
}

D008[AttendanceRecord] {
  bigint attendanceRecordId PK "出勤紀錄ID"
  bigint employeeId FK "員工ID"
  timestamptz clockInAt "上班時間"
  timestamptz clockOutAt "下班時間"
  varchar attendanceStatus "出勤狀態"
  text anomalyNote "異常註記"
}

D009[AttendanceCorrectionRequest] {
  bigint correctionRequestId PK "補登申請ID"
  bigint employeeId FK "員工ID"
  date requestDate "申請日期"
  text correctionContent "修正內容"
  text reason "申請原因"
  varchar reviewStatus "審核狀態"
  text reviewer "審核人"
  timestamptz reviewedAt "審核時間"
}

D010[Schedule] {
  bigint scheduleId PK "班表ID"
  bigint branchId FK "分店ID"
  daterange schedulePeriod "排班期間"
  varchar publishStatus "發布狀態"
  timestamptz publishedAt "發布時間"
}

D011[Shift] {
  bigint shiftId PK "班次ID"
  varchar shiftName "班次名稱"
  time startTime "上班時間"
  time endTime "下班時間"
  interval breakDuration "休息時間"
}

D012[ShiftAssignment] {
  bigint shiftAssignmentId PK "排班紀錄ID"
  bigint scheduleId FK "班表ID"
  bigint employeeId FK "員工ID"
  bigint shiftId FK "班次ID"
  date assignmentDate "排班日期"
  varchar assignmentStatus "排班狀態"
}

D013[ShiftPreference] {
  bigint preferenceId PK "需求ID"
  bigint employeeId FK "員工ID"
  date preferredWorkDate "指定上班日"
  date preferredOffDate "指定休息日"
  varchar availableTimeSlot "可工作時段"
  timestamptz submittedAt "提交時間"
}

D014[SchedulingRule] {
  bigint ruleId PK "規則ID"
  bigint branchId FK "分店ID"
  numeric maxWorkHours "工時上限"
  integer consecutiveWorkDays "連續上班天數"
  varchar staffingRequirement "時段人力需求"
}

D015[ShiftSwapRequest] {
  bigint requestId PK "申請ID"
  bigint originalShiftAssignmentId FK "原排班紀錄ID"
  bigint requestingEmployeeId FK "申請員工ID"
  bigint invitedEmployeeId FK "受邀員工ID"
  varchar requestType "申請類型"
  varchar requestStatus "申請狀態"
  timestamptz requestedAt "申請時間"
}

D016[ShiftSwapResponse] {
  bigint responseId PK "回應ID"
  bigint requestId FK "申請ID"
  bigint respondingEmployeeId FK "回應員工ID"
  varchar responseResult "回應結果"
  timestamptz respondedAt "回應時間"
}

D017[ReportExportRecord] {
  bigint exportRecordId PK "匯出紀錄ID"
  bigint employeeId FK "員工ID"
  varchar reportType "報表類型"
  daterange dataPeriod "資料期間"
  timestamptz exportedAt "匯出時間"
  varchar fileReference "檔案參照"
}

D018[AuditLog] {
  bigint auditLogId PK "稽核紀錄ID"
  bigint employeeId FK "員工ID"
  varchar operationType "操作類型"
  varchar dataType "資料類型"
  varchar dataIdentifier "資料識別碼"
  text operationContent "操作內容"
  varchar operationResult "操作結果"
  timestamptz operatedAt "操作時間"
}

D001 ||--o{ D002 : "contains"
D002 ||--o{ D003 : "contains"
D002 ||--o{ D010 : "contains"
D002 ||--o{ D014 : "contains"
D003 ||--o{ D005 : "contains"
D003 ||--o{ D007 : "contains"
D003 ||--o{ D008 : "contains"
D003 ||--o{ D009 : "contains"
D003 ||--o{ D013 : "contains"
D003 ||--o{ D015 : "contains"
D010 ||--o{ D012 : "contains"
D015 ||--o| D016 : "contains"
D004 ||--o{ D005 : "references"
D011 ||--o{ D012 : "references"
D003 }o--o{ D004 : "references"
D006 ||--o{ D007 : "references"
D003 ||--o{ D017 : "contains"
D003 ||--o{ D018 : "contains"
```

## 備註

- 來源：report.md 行 1582–1758（3-4-2 組織、人員與排班）；D017、D018 欄位見行 2514–2532，關係見行 2582–2583。
- 包含 D 編號：D001–D018（18 個實體）。
- 服務：S001 排班服務（SchedulingService）協調 D010、D015，不列入實體圖。
- 跨模組：D017 報表匯出紀錄、D018 操作稽核紀錄另屬模組 07 報表稽核；D003–D017、D003–D018 關係取自 3-4-7。
- 查詢結果（非實體）：無。
