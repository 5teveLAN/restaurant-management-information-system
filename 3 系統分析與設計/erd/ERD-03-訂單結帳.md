# ERD-03 訂單結帳

訂單與結帳管理模組的實體關聯圖（來源：report.md 3-4-4，對應 Thing 表 D 編號）。

```mermaid
erDiagram
direction LR

D020[MenuItem] {
  bigint menuItemId PK "品項ID"
  bigint menuId FK "菜單ID"
  bigint categoryId FK "分類ID"
  varchar itemName "餐點名稱"
  text description "餐點說明"
  varchar itemStatus "品項狀態"
}

D026[DiningTable] {
  bigint diningTableId PK "桌位ID"
  bigint branchId FK "分店ID"
  varchar tableNumber "桌號"
  integer capacity "容納人數"
  varchar tableStatus "桌位狀態"
}

D030[Order] {
  bigint orderId PK "訂單ID"
  bigint branchId FK "分店ID"
  bigint diningTableId FK "桌位ID"
  timestamptz createdAt "建立時間"
  varchar orderStatus "訂單狀態"
}

D031[OrderLine] {
  bigint orderLineId PK "明細ID"
  bigint orderId FK "訂單ID"
  bigint menuItemId FK "品項ID"
  bigint memberId FK "會員ID"
  varchar itemNameSnapshot "餐點名稱快照"
  numeric orderedUnitPrice "下單單價"
  numeric quantity "數量"
  text customizationRequest "客製需求"
}

D032[OrderChangeLog] {
  bigint changeLogId PK "異動ID"
  bigint orderId FK "訂單ID"
  varchar changeType "異動類型"
  text changeContent "異動內容"
  text operator "操作人"
  timestamptz changedAt "異動時間"
}

D033[KitchenTicket] {
  bigint kitchenTicketId PK "出餐工作ID"
  bigint orderLineId FK "訂單明細ID"
  varchar servingStatus "出餐狀態"
  timestamptz startedAt "開始時間"
  timestamptz completedAt "完成時間"
}

D034[Checkout] {
  bigint checkoutId PK "結帳ID"
  bigint orderId FK "訂單ID"
  text subtotal "小計"
  numeric discountAmount "折扣金額"
  numeric amountDue "應付金額"
  numeric amountPaid "實付金額"
  timestamptz checkoutTime "結帳時間"
}

D035[Payment] {
  bigint paymentId PK "付款交易ID"
  bigint checkoutId FK "結帳ID"
  varchar paymentMethod "付款方式"
  numeric paymentAmount "付款金額"
  varchar transactionStatus "交易狀態"
  timestamptz transactionTime "交易時間"
}

D036[PaymentGatewayTransaction] {
  bigint gatewayTransactionId PK "金流交易ID"
  bigint paymentId FK "付款交易ID"
  varchar platformTransactionNo "平台交易編號"
  varchar requestId "請求識別碼"
  varchar authorizationResult "授權結果"
  timestamptz callbackAt "回傳時間"
}

D037[PaymentReceipt] {
  bigint receiptId PK "憑證ID"
  bigint paymentId FK "付款交易ID"
  varchar receiptNo "憑證編號"
  varchar receiptType "憑證類型"
  timestamptz issuedAt "開立時間"
}

D038[PosTransaction] {
  bigint posTransactionId PK "POS交易ID"
  bigint orderId FK "訂單ID"
  varchar posOrderNo "POS單號"
  varchar syncStatus "同步狀態"
  timestamptz syncedAt "同步時間"
}

D026 ||--o{ D030 : "contains"
D030 ||--o{ D031 : "contains"
D030 ||--o{ D032 : "contains"
D030 ||--o{ D033 : "contains"
D030 ||--|| D034 : "contains"
D030 ||--|| D038 : "contains"
D031 ||--|| D033 : "contains"
D034 ||--o{ D035 : "contains"
D035 ||--o| D036 : "contains"
D035 ||--o| D037 : "contains"
D020 ||--o{ D031 : "references"
```

## 備註

- 來源：report.md 行 1904–2041（3-4-4 訂單與結帳管理）。
- 包含 D 編號：D020、D026、D030–D038（12 個實體）。
- 服務：S002 訂單結帳服務（OrderCheckoutService）協調 D030、D034、D035，不列入實體圖。
- 跨模組：D030 的 branchId 參照 D002 分店；D031、D020 的菜單與會員參照（D019、D039）見其他模組。
- 查詢結果（非實體）：無。
