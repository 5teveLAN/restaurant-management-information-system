# ERD-00 總覽

全系統實體關聯圖總覽（61 個保存實體，省略欄位；明細見 ERD-01 ~ ERD-07）。查詢結果 D062–D064 不是實體，不列圖中。

```mermaid
erDiagram
direction LR

D001[HeadOffice]
D002[Branch]
D003[Employee]
D004[Role]
D005[EmployeeRole]
D006[PayrollRule]
D007[PayrollRecord]
D008[AttendanceRecord]
D009[AttendanceCorrectionRequest]
D010[Schedule]
D011[Shift]
D012[ShiftAssignment]
D013[ShiftPreference]
D014[SchedulingRule]
D015[ShiftSwapRequest]
D016[ShiftSwapResponse]
D017[ReportExportRecord]
D018[AuditLog]
D019[Menu]
D020[MenuItem]
D021[MenuCategory]
D022[PriceRecord]
D023[BranchItemAvailability]
D024[RecipeLine]
D025[Promotion]
D030[Order]
D031[OrderLine]
D042[Coupon]
D043[CouponRedemption]
D026[DiningTable]
D032[OrderChangeLog]
D033[KitchenTicket]
D034[Checkout]
D035[Payment]
D036[PaymentGatewayTransaction]
D037[PaymentReceipt]
D038[PosTransaction]
D027[ReservationSlot]
D028[Reservation]
D029[WaitlistEntry]
D039[Member]
D040[PointTransaction]
D041[PointRule]
D044[Survey]
D045[SurveyQuestion]
D046[QuestionOption]
D047[SurveyResponse]
D048[SurveyAnswer]
D049[SurveyReply]
D050[Ingredient]
D051[BranchInventory]
D052[InventoryTransaction]
D053[LowStockAlert]
D054[PrepNotification]
D055[Supplier]
D056[SupplierItem]
D057[PurchaseOrder]
D058[PurchaseOrderLine]
D059[Shipment]
D060[GoodsReceipt]
D061[GoodsReceiptLine]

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
D001 ||--o{ D019 : "contains"
D002 ||--o{ D023 : "contains"
D019 ||--o{ D020 : "contains"
D020 ||--o{ D022 : "contains"
D020 ||--o{ D023 : "contains"
D020 ||--o{ D024 : "contains"
D030 ||--o{ D031 : "contains"
D021 ||--o{ D020 : "references"
D025 ||--o{ D042 : "references"
D020 ||--o{ D031 : "references"
D042 ||--o| D043 : "contains"
D030 ||--o{ D043 : "references"
D026 ||--o{ D030 : "contains"
D030 ||--o{ D032 : "contains"
D030 ||--o{ D033 : "contains"
D030 ||--|| D034 : "contains"
D030 ||--|| D038 : "contains"
D031 ||--|| D033 : "contains"
D034 ||--o{ D035 : "contains"
D035 ||--o| D036 : "contains"
D035 ||--o| D037 : "contains"
D002 ||--o{ D026 : "contains"
D002 ||--o{ D027 : "contains"
D002 ||--o{ D028 : "contains"
D002 ||--o{ D029 : "contains"
D027 ||--o{ D028 : "references"
D039 ||--o{ D028 : "references"
D039 ||--o{ D029 : "references"
D001 ||--o{ D041 : "contains"
D001 ||--o{ D044 : "contains"
D039 ||--o{ D040 : "contains"
D039 ||--o{ D042 : "contains"
D044 ||--o{ D045 : "contains"
D045 ||--o{ D046 : "contains"
D044 ||--o{ D047 : "contains"
D047 ||--o{ D048 : "contains"
D047 ||--o{ D049 : "contains"
D039 ||--o{ D047 : "references"
D045 ||--o{ D048 : "references"
D046 ||--o{ D048 : "references"
D003 ||--o{ D049 : "references"
D001 ||--o{ D055 : "contains"
D002 ||--o{ D051 : "contains"
D002 ||--o{ D057 : "contains"
D051 ||--o{ D052 : "contains"
D051 ||--o{ D053 : "contains"
D055 ||--o{ D056 : "contains"
D057 ||--o{ D058 : "contains"
D057 ||--o{ D059 : "contains"
D057 ||--o{ D060 : "contains"
D060 ||--o{ D061 : "contains"
D050 ||--o{ D051 : "references"
D050 ||--o{ D056 : "references"
D055 ||--o{ D057 : "references"
D057 ||--o{ D054 : "references"
D050 ||--o{ D054 : "references"
D020 }o--o{ D050 : "references"
```

## 備註

- 來源：report.md 3-4 節（7 張模組圖）與附錄 B；模組圖 ERD-01 ~ ERD-07。
- 本圖只放實體與關聯，欄位（PK/FK）在各模組圖。
- 查詢結果（非實體）：D062 OperationsReport、D063 AvailableSeating、D064 WaitlistStatus。
- 服務類別 S001–S005 不是資料表，不列入 ERD；其協調流程見 Class diagram（CD-00）。
