# ERD-05 會員問卷

會員連結點數紀錄與優惠券；問卷包含題目，填答則連結答案與回覆（來源：report.md 3-4-6）。

```mermaid
erDiagram
direction LR

D001[HeadOffice] {
  bigint headOfficeId PK "總店ID"
  varchar name "總店名稱"
}

D003[Employee] {
  bigint employeeId PK "員工ID"
  bigint branchId FK "分店ID"
  varchar name "姓名"
  varchar contactInfo "聯絡方式"
  date hiredAt "到職日期"
  varchar employmentStatus "在職狀態"
}

D025[Promotion] {
  bigint promotionId PK "活動ID"
  varchar name "活動名稱"
  text discountCondition "優惠條件"
  timestamptz startAt "開始時間"
  timestamptz endAt "結束時間"
  varchar status "活動狀態"
}

D039[Member] {
  bigint memberId PK "會員ID"
  varchar name "姓名"
  varchar phone "聯絡電話"
  varchar email "電子郵件"
  varchar accountStatus "帳號狀態"
  timestamptz registeredAt "註冊時間"
}

D040[PointTransaction] {
  bigint pointTransactionId PK "點數紀錄ID"
  bigint memberId FK "會員ID"
  bigint orderId FK "訂單ID"
  varchar transactionType "異動類型"
  numeric points "點數數量"
  timestamptz occurredAt "異動時間"
  timestamptz expiresAt "到期時間"
}

D041[PointRule] {
  bigint ruleId PK "規則ID"
  text spendingThreshold "消費門檻"
  numeric points "點數數量"
  text redemptionRule "兌換規則"
  timestamptz effectiveAt "生效時間"
  timestamptz expiresAt "到期時間"
}

D042[Coupon] {
  bigint couponId PK "優惠券ID"
  bigint memberId FK "會員ID"
  bigint promotionId FK "活動ID"
  text discountContent "優惠內容"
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

D044[Survey] {
  bigint surveyId PK "問卷ID"
  bigint headOfficeId FK "總店ID"
  varchar name "問卷名稱"
  varchar publishStatus "發布狀態"
  timestamptz effectiveAt "生效時間"
  timestamptz expiresAt "到期時間"
}

D045[SurveyQuestion] {
  bigint questionId PK "題目ID"
  bigint surveyId FK "問卷ID"
  text content "題目內容"
  varchar questionType "題目類型"
  integer sortOrder "排序"
}

D046[QuestionOption] {
  bigint optionId PK "選項ID"
  bigint questionId FK "題目ID"
  text content "選項內容"
  integer sortOrder "排序"
}

D047[SurveyResponse] {
  bigint responseId PK "填答ID"
  bigint surveyId FK "問卷ID"
  bigint memberId FK "會員ID"
  bigint branchId FK "分店ID"
  bigint orderId FK "訂單ID"
  timestamptz respondedAt "填答時間"
}

D048[SurveyAnswer] {
  bigint answerId PK "答案ID"
  bigint responseId FK "填答ID"
  bigint questionId FK "題目ID"
  bigint optionId FK "選項ID"
  text textOpinion "文字意見"
}

D049[SurveyReply] {
  bigint replyId PK "回覆ID"
  bigint responseId FK "填答ID"
  bigint employeeId FK "員工ID"
  text content "回覆內容"
  timestamptz repliedAt "回覆時間"
}

D001 ||--o{ D041 : "contains"
D001 ||--o{ D044 : "contains"
D025 ||--o{ D042 : "contains"
D039 ||--o{ D040 : "contains"
D039 ||--o{ D042 : "contains"
D042 ||--o| D043 : "has"
D044 ||--o{ D045 : "contains"
D045 ||--o{ D046 : "contains"
D044 ||--o{ D047 : "contains"
D047 ||--o{ D048 : "contains"
D047 ||--o{ D049 : "contains"
D039 ||--o{ D047 : "references"
D045 ||--o{ D048 : "references"
D046 ||--o{ D048 : "references"
D003 ||--o{ D049 : "references"
```

## 備註
- 來源：report.md 行 2145–2296（3-4-6 會員與問卷管理）
- 包含 D 編號：D001, D003, D025, D039–D049
- 跨模組：D001 總店、D003 員工、D025 促銷活動為跨模組共用實體，本檔重新宣告
- 查詢結果（非實體）：無
