




```mermaid
classDiagram
direction LR

class D020["餐點品項"]
D020 : -BIGINT 品項ID
D020 : -BIGINT 菜單ID
D020 : -BIGINT 分類ID
D020 : -VARCHAR（255） 餐點名稱
D020 : -TEXT 餐點說明
D020 : -VARCHAR（40） 品項狀態
D020 : +更新品項狀態(狀態)
D020 : +更新餐點資料(名稱,說明)
D020 : +判斷可點餐(供應狀態)
class D026["桌位"]
D026 : -BIGINT 桌位ID
D026 : -BIGINT 分店ID
D026 : -VARCHAR（255） 桌號
D026 : -INTEGER 容納人數
D026 : -VARCHAR（40） 桌位狀態
D026 : +更新桌位狀態(狀態)
D026 : +檢查容納人數(人數)
class D030["訂單"]
D030 : -BIGINT 訂單ID
D030 : -BIGINT 分店ID
D030 : -BIGINT 桌位ID
D030 : -TIMESTAMPTZ 建立時間
D030 : -VARCHAR（40） 訂單狀態
D030 : +新增明細(訂單明細)
D030 : +確認訂單()
D030 : +開始製作()
D030 : +完成出餐()
D030 : +完成訂單()
D030 : +取消訂單()
D030 : +檢查可修改()
class D031["訂單明細"]
D031 : -BIGINT 明細ID
D031 : -BIGINT 訂單ID
D031 : -BIGINT 品項ID
D031 : -BIGINT 會員ID
D031 : -VARCHAR（255） 餐點名稱快照
D031 : -NUMERIC（12，2） 下單單價
D031 : -NUMERIC（12，3） 數量
D031 : -TEXT 客製需求
D031 : +計算明細金額()
D031 : +調整數量(數量)
D031 : +更新客製需求(需求)
class D032["訂單異動紀錄"]
D032 : -BIGINT 異動ID
D032 : -BIGINT 訂單ID
D032 : -VARCHAR（40） 異動類型
D032 : -TEXT 異動內容
D032 : -TEXT 操作人
D032 : -TIMESTAMPTZ 異動時間
D032 : +建立訂單異動(異動內容)
D032 : +建立異動紀錄(異動內容)
class D033["出餐工作"]
D033 : -BIGINT 出餐工作ID
D033 : -BIGINT 訂單明細ID
D033 : -VARCHAR（40） 出餐狀態
D033 : -TIMESTAMPTZ 開始時間
D033 : -TIMESTAMPTZ 完成時間
D033 : +更新出餐狀態(狀態)
D033 : +開始出餐(時間)
D033 : +完成出餐(時間)
class D034["結帳紀錄"]
D034 : -BIGINT 結帳ID
D034 : -BIGINT 訂單ID
D034 : -TEXT 小計
D034 : -NUMERIC（12，2） 折扣金額
D034 : -NUMERIC（12，2） 應付金額
D034 : -NUMERIC（12，2） 實付金額
D034 : -TIMESTAMPTZ 結帳時間
D034 : +計算應付金額()
D034 : +計算折扣(優惠資料)
D034 : +檢查付款完成(付款交易)
class D035["付款交易"]
D035 : -BIGINT 付款交易ID
D035 : -BIGINT 結帳ID
D035 : -VARCHAR（40） 付款方式
D035 : -NUMERIC（12，2） 付款金額
D035 : -VARCHAR（40） 交易狀態
D035 : -TIMESTAMPTZ 交易時間
D035 : +更新交易狀態(交易結果)
D035 : +判斷付款成功()
D035 : +記錄付款失敗()
class D036["金流交易"]
D036 : -BIGINT 金流交易ID
D036 : -BIGINT 付款交易ID
D036 : -VARCHAR（100） 平台交易編號
D036 : -VARCHAR（100） 請求識別碼
D036 : -VARCHAR（40） 授權結果
D036 : -TIMESTAMPTZ 回傳時間
D036 : +記錄授權結果(授權結果)
D036 : +檢查請求識別碼(識別碼)
class D037["付款憑證"]
D037 : -BIGINT 憑證ID
D037 : -BIGINT 付款交易ID
D037 : -VARCHAR（100） 憑證編號
D037 : -VARCHAR（40） 憑證類型
D037 : -TIMESTAMPTZ 開立時間
D037 : +記錄憑證資訊(開立時間)
D037 : +取得憑證資訊()
class D038["POS交易"]
D038 : -BIGINT POS交易ID
D038 : -BIGINT 訂單ID
D038 : -VARCHAR（100） POS單號
D038 : -VARCHAR（40） 同步狀態
D038 : -TIMESTAMPTZ 同步時間
D038 : +同步交易(訂單資料)
D038 : +記錄同步結果(狀態,時間)
class S002["訂單結帳服務"]
S002 : +建立訂單(訂單資料)
S002 : +套用會員優惠(訂單ID,會員ID)
S002 : +提出付款申請(結帳ID,付款方式)
S002 : +處理付款回傳(交易結果)

D026 "1" --> "*" D030 : 一對多（桌位－訂單）
D030 "1" --> "*" D031 : 一對多（訂單－訂單明細）
D030 "1" --> "*" D032 : 一對多（訂單－異動紀錄）
D030 "1" --> "*" D033 : 一對多（訂單－出餐工作）
D030 "1" --> "1" D034 : 一對一（訂單－結帳紀錄，推定）
D030 "1" --> "1" D038 : 一對一（訂單－POS交易，推定）
D031 "1" --> "1" D033 : 一對一（訂單明細－出餐工作，推定）
D034 "1" --> "*" D035 : 一對多（結帳－付款交易）
D035 "1" --> "0..1" D036 : 一對一（付款－金流交易，至多一筆）
D035 "1" --> "0..1" D037 : 一對一（付款－付款憑證，至多一筆）
D020 "1" .. "*" D031 : 一對多（餐點品項－訂單明細）
S002 ..> D030
S002 ..> D034
S002 ..> D035
```


```mermaid
classDiagram
direction LR

class D035["付款交易"]
D035 : -BIGINT 付款交易ID
D035 : -BIGINT 結帳ID
D035 : -VARCHAR（40） 付款方式
D035 : -NUMERIC（12，2） 付款金額
D035 : -VARCHAR（40） 交易狀態
D035 : -TIMESTAMPTZ 交易時間
D035 : +更新交易狀態(交易結果)
D035 : +判斷付款成功()
D035 : +記錄付款失敗()
class D036["金流交易"]
D036 : -BIGINT 金流交易ID
D036 : -BIGINT 付款交易ID
D036 : -VARCHAR（100） 平台交易編號
D036 : -VARCHAR（100） 請求識別碼
D036 : -VARCHAR（40） 授權結果
D036 : -TIMESTAMPTZ 回傳時間
D036 : +記錄授權結果(授權結果)
D036 : +檢查請求識別碼(識別碼)
class S002["訂單結帳服務"]
S002 : +建立訂單(訂單資料)
S002 : +套用會員優惠(訂單ID,會員ID)
S002 : +提出付款申請(結帳ID,付款方式)
S002 : +處理付款回傳(交易結果)

D035 "1" --> "0..1" D036 : 一對一（付款－金流交易，至多一筆）
S002 ..> D035 : 訂單結帳服務使用
```

讓我釐清一下：
1. Things -> Data Model
2. Data Model (可改成ERD)
3. OO 另外畫

Domain
Class
Diagram