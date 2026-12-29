# ERD-04 預約候位

預約與候位管理模組的實體關聯圖（來源：report.md 3-4-5，對應 Thing 表 D 編號）。

```mermaid
erDiagram
direction LR

D002[Branch] {
  bigint branchId PK "分店ID"
  varchar branchName "分店名稱"
  varchar branchAddress "分店地址"
  varchar contactPhone "聯絡電話"
  varchar businessStatus "營業狀態"
}

D026[DiningTable] {
  bigint diningTableId PK "桌位ID"
  bigint branchId FK "分店ID"
  varchar tableNumber "桌號"
  integer capacity "容納人數"
  varchar tableStatus "桌位狀態"
}

D027[ReservationSlot] {
  bigint slotId PK "時段ID"
  bigint branchId FK "分店ID"
  timestamptz startTime "開始時間"
  timestamptz endTime "結束時間"
  integer bookableCapacity "可預約容量"
}

D028[Reservation] {
  bigint reservationId PK "預約ID"
  bigint memberId FK "會員ID"
  bigint branchId FK "分店ID"
  bigint reservationSlotId FK "預約時段ID"
  integer partySize "用餐人數"
  varchar contactInfo "聯絡資訊"
  varchar reservationStatus "預約狀態"
  timestamptz createdAt "建立時間"
}

D029[WaitlistEntry] {
  bigint waitlistId PK "候位ID"
  bigint memberId FK "會員ID"
  bigint branchId FK "分店ID"
  integer waitlistNumber "候位號碼"
  integer partySize "用餐人數"
  timestamptz registeredAt "登記時間"
  varchar waitlistStatus "候位狀態"
}

D039[Member] {
  bigint memberId PK "會員ID"
  varchar name "姓名"
  varchar contactPhone "聯絡電話"
  varchar email "電子郵件"
  varchar accountStatus "帳號狀態"
  timestamptz registeredAt "註冊時間"
}

D002 ||--o{ D026 : "contains"
D002 ||--o{ D027 : "contains"
D002 ||--o{ D028 : "contains"
D002 ||--o{ D029 : "contains"
D027 ||--o{ D028 : "references"
D039 ||--o{ D028 : "references"
D039 ||--o{ D029 : "references"
```

## 備註

- 來源：report.md 行 2043–2143（3-4-5 預約與候位管理）。
- 包含 D 編號：D002、D026–D029、D039（6 個實體）。
- 服務：S003 預約候位服務（ReservationWaitlistService）協調 D028、D029，不列入實體圖。
- 跨模組：D026 桌位亦屬模組 03 訂單結帳；D039 會員亦屬模組 05 會員問卷；D028、D029 的 branchId 參照 D002。
- 查詢結果（非實體）：D063 可預約座位資訊（由 D027、D028 計算，report.md 行 2136–2137）、D064 候位進度與叫號資訊（由 D029 計算，report.md 行 2138）；皆不列入實體圖與關係線。
