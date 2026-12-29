# ERD-06 庫存採購

分店庫存記錄原物料數量，採購單包含採購明細，並連結出貨與進貨驗收紀錄（來源：report.md 3-4-7）。

```mermaid
erDiagram
direction LR

D001[HeadOffice] {
  bigint headOfficeId PK "總店ID"
  varchar name "總店名稱"
}

D002[Branch] {
  bigint branchId PK "分店ID"
  varchar name "分店名稱"
  varchar address "分店地址"
  varchar phone "聯絡電話"
  varchar businessStatus "營業狀態"
}

D020[MenuItem] {
  bigint menuItemId PK "品項ID"
  bigint menuId FK "菜單ID"
  bigint categoryId FK "分類ID"
  varchar name "餐點名稱"
  text description "餐點說明"
  varchar status "品項狀態"
}

D050[Ingredient] {
  bigint ingredientId PK "原物料ID"
  varchar name "原物料名稱"
  varchar unit "計量單位"
  varchar status "原物料狀態"
}

D051[BranchInventory] {
  bigint inventoryId PK "庫存ID"
  bigint branchId FK "分店ID"
  bigint ingredientId FK "原物料ID"
  numeric currentQuantity "現有數量"
  numeric safetyStockLevel "安全庫存水位"
  timestamptz lastStocktakeAt "最後盤點時間"
}

D052[InventoryTransaction] {
  bigint transactionId PK "異動ID"
  bigint inventoryId FK "庫存ID"
  varchar transactionType "異動類型"
  numeric quantity "異動數量"
  bigint sourceDocumentId "來源單據ID"
  text operator "操作人"
  timestamptz occurredAt "異動時間"
}

D053[LowStockAlert] {
  bigint alertId PK "警示ID"
  bigint inventoryId FK "庫存ID"
  numeric triggeredQuantity "觸發數量"
  varchar handlingStatus "處理狀態"
  timestamptz createdAt "建立時間"
  timestamptz handledAt "處理時間"
}

D054[PrepNotification] {
  bigint prepNotificationId PK "備料通知ID"
  bigint branchId FK "分店ID"
  bigint purchaseOrderId FK "採購單ID"
  bigint ingredientId FK "原物料ID"
  numeric requiredQuantity "需求數量"
  varchar notificationStatus "通知狀態"
  timestamptz createdAt "建立時間"
}

D055[Supplier] {
  bigint supplierId PK "供應商ID"
  bigint headOfficeId FK "總店ID"
  varchar name "供應商名稱"
  varchar contactInfo "聯絡資訊"
  varchar supplierStatus "供應商狀態"
}

D056[SupplierItem] {
  bigint supplierItemId PK "供應商品項ID"
  bigint supplierId FK "供應商ID"
  bigint ingredientId FK "原物料ID"
  numeric quotedPrice "供應商報價"
  text minimumOrderQuantity "最小訂購量"
  integer leadTimeDays "供貨天數"
}

D057[PurchaseOrder] {
  bigint purchaseOrderId PK "採購單ID"
  bigint branchId FK "分店ID"
  bigint supplierId FK "供應商ID"
  bigint employeeId FK "員工ID"
  date purchaseDate "採購日期"
  varchar purchaseStatus "採購狀態"
  date expectedArrivalDate "預計到貨日"
}

D058[PurchaseOrderLine] {
  bigint purchaseOrderLineId PK "採購明細ID"
  bigint purchaseOrderId FK "採購單ID"
  bigint ingredientId FK "原物料ID"
  numeric purchaseQuantity "採購數量"
  numeric unitPrice "採購單價"
}

D059[Shipment] {
  bigint shipmentId PK "出貨紀錄ID"
  bigint purchaseOrderId FK "採購單ID"
  bigint supplierId FK "供應商ID"
  varchar ingredientNameSnapshot "原物料名稱快照"
  timestamptz shippedAt "出貨時間"
  date expectedArrivalDate "預計到貨日"
  varchar arrivalStatus "到貨狀態"
}

D060[GoodsReceipt] {
  bigint goodsReceiptId PK "驗收單ID"
  bigint purchaseOrderId FK "採購單ID"
  bigint branchId FK "分店ID"
  bigint employeeId FK "員工ID"
  timestamptz arrivedAt "到貨時間"
  varchar inspectionStatus "驗收狀態"
}

D061[GoodsReceiptLine] {
  bigint goodsReceiptLineId PK "驗收明細ID"
  bigint goodsReceiptId FK "驗收單ID"
  bigint purchaseOrderLineId FK "採購明細ID"
  numeric arrivedQuantity "實到數量"
  numeric acceptedQuantity "驗收數量"
  varchar inspectionResult "驗收結果"
}

D001 ||--o{ D002 : "contains"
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
- 來源：report.md 行 2298–2476（3-4-7 庫存與採購管理）
- 包含 D 編號：D001, D002, D020, D050–D061
- 服務：S004 庫存採購服務（InventoryPurchasingService）依賴 D051 分店庫存、D057 採購單、D060 進貨驗收單；服務非實體，不放入 ERD
- 跨模組：D001 總店、D002 分店、D020 餐點品項為跨模組共用實體，本檔重新宣告；D020 與 D050 為多對多（經食譜明細 D024）
- 查詢結果（非實體）：無
