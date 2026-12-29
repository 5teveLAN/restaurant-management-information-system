# ERD-07 報表稽核

報表匯出與操作稽核紀錄參照員工，並透過排班紀錄與班表建立關聯；營運分析報表由相關營運資料計算（來源：report.md 3-4-8）。

```mermaid
erDiagram
direction LR

D003[Employee] {
  bigint employeeId PK "員工ID"
  bigint branchId FK "分店ID"
  varchar name "姓名"
  varchar contactInfo "聯絡方式"
  date hiredAt "到職日期"
  varchar employmentStatus "在職狀態"
}

D010[Schedule] {
  bigint scheduleId PK "班表ID"
  bigint branchId FK "分店ID"
  daterange schedulingPeriod "排班期間"
  varchar publishStatus "發布狀態"
  timestamptz publishedAt "發布時間"
}

D012[ShiftAssignment] {
  bigint shiftAssignmentId PK "排班紀錄ID"
  bigint scheduleId FK "班表ID"
  bigint employeeId FK "員工ID"
  bigint shiftId FK "班次ID"
  date assignmentDate "排班日期"
  varchar assignmentStatus "排班狀態"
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

D030[Order] {
  bigint orderId PK "訂單ID"
  bigint branchId FK "分店ID"
  bigint diningTableId FK "桌位ID"
  timestamptz createdAt "建立時間"
  varchar orderStatus "訂單狀態"
}

D039[Member] {
  bigint memberId PK "會員ID"
  varchar name "姓名"
  varchar phone "聯絡電話"
  varchar email "電子郵件"
  varchar accountStatus "帳號狀態"
  timestamptz registeredAt "註冊時間"
}

D051[BranchInventory] {
  bigint inventoryId PK "庫存ID"
  bigint branchId FK "分店ID"
  bigint ingredientId FK "原物料ID"
  numeric currentQuantity "現有數量"
  numeric safetyStockLevel "安全庫存水位"
  timestamptz lastStocktakeAt "最後盤點時間"
}

D003 ||--o{ D017 : "references"
D003 ||--o{ D018 : "references"
D010 ||--o{ D012 : "contains"
```

## 備註
- 來源：report.md 行 2478–2593（3-4-8 報表與稽核）
- 包含 D 編號：D003, D010, D012, D017, D018, D030, D039, D051
- 服務：S005 報表查詢服務（ReportQueryService）依賴 D062 營運分析報表（查詢結果）與 D017 報表匯出紀錄；服務非實體，不放入 ERD
- 跨模組：D003 員工、D010 班表、D012 排班紀錄、D030 訂單、D039 會員、D051 分店庫存為跨模組共用實體，本檔重新宣告
- 查詢結果（非實體）：D062 營運分析報表（OperationsReport）、D063 可預約座位資訊（AvailableSeating）、D064 候位進度與叫號資訊（WaitlistStatus）；皆不入 ERD，D030/D010/D051/D039 對 D062 的多對多關係亦不畫成實體關聯線
