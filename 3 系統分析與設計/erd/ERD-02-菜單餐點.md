# ERD-02 菜單餐點

菜單與餐點管理模組的實體關聯圖（來源：report.md 3-4-3，對應 Thing 表 D 編號）。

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

D019[Menu] {
  bigint menuId PK "菜單ID"
  bigint headOfficeId FK "總店ID"
  varchar menuName "菜單名稱"
  text version "版本"
  daterange effectivePeriod "生效期間"
  varchar publishStatus "發布狀態"
}

D020[MenuItem] {
  bigint menuItemId PK "品項ID"
  bigint menuId FK "菜單ID"
  bigint categoryId FK "分類ID"
  varchar itemName "餐點名稱"
  text description "餐點說明"
  varchar itemStatus "品項狀態"
}

D021[MenuCategory] {
  bigint categoryId PK "分類ID"
  varchar categoryName "分類名稱"
  integer sortOrder "排序"
}

D022[PriceRecord] {
  bigint priceRecordId PK "價格紀錄ID"
  bigint menuItemId FK "品項ID"
  numeric price "售價"
  timestamptz effectiveAt "生效時間"
  timestamptz expiresAt "失效時間"
}

D023[BranchItemAvailability] {
  bigint availabilityId PK "供應狀態ID"
  bigint branchId FK "分店ID"
  bigint menuItemId FK "品項ID"
  varchar availabilityStatus "供應狀態"
  timestamptz updatedAt "更新時間"
}

D024[RecipeLine] {
  bigint recipeLineId PK "食譜明細ID"
  bigint menuItemId FK "品項ID"
  bigint ingredientId FK "原物料ID"
  numeric quantityPerServing "每份用量"
  varchar unit "計量單位"
}

D025[Promotion] {
  bigint promotionId PK "活動ID"
  varchar promotionName "活動名稱"
  text discountCondition "優惠條件"
  timestamptz startAt "開始時間"
  timestamptz endAt "結束時間"
  varchar promotionStatus "活動狀態"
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

D042[Coupon] {
  bigint couponId PK "優惠券ID"
  bigint memberId FK "會員ID"
  bigint promotionId FK "活動ID"
  text couponContent "優惠內容"
  text usageCondition "使用條件"
  timestamptz effectiveAt "生效時間"
  timestamptz expiresAt "到期時間"
  varchar usageStatus "使用狀態"
}

D043[CouponRedemption] {
  bigint redemptionId PK "核銷ID"
  bigint couponId FK "優惠券ID"
  bigint memberId FK "會員ID"
  bigint orderId FK "訂單ID"
  timestamptz redeemedAt "核銷時間"
}

D001 ||--o{ D002 : "contains"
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
```

## 備註

- 來源：report.md 行 1760–1902（3-4-3 菜單與餐點管理）。
- 包含 D 編號：D001、D002、D019–D025、D030、D031、D042、D043（14 個實體）。
- 跨模組：D024 的 ingredientId 參照 D050 原物料；D031、D042、D043 的 memberId 參照 D039 會員；D030 的 branchId、diningTableId 分別參照 D002、D026；D042 關聯 D039 會員與 D025 促銷活動，這些被參照實體未在本模組完整宣告。
- 服務：本模組無專屬服務。
- 查詢結果（非實體）：無。
