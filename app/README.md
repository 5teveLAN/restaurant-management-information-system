# 餐廳管理資訊系統（app）

前後端分離，npm workspaces：`server`（Node.js 24＋TypeScript＋Express）與 `web`（React＋Vite＋TypeScript）。
目前已完成共用基礎模組 `core`：總部、分店、員工、角色權限（UC01 查詢員工資料、UC02 編輯員工資料）。

## 怎麼跑（在 `app/` 執行）

```bash
# 1. 裝套件
npm ci

# 2. 起資料庫與 Redis（Docker）
docker compose up -d

# 3. 建表（可加 `npm run seed --workspace server` 寫入種子資料）
npm run migrate

# 4. 啟動前後端（API http://localhost:3000、首頁 http://localhost:5173）
npm run dev
```

其他指令：

| 指令 | 作用 |
|---|---|
| `npm run lint` | 程式風格檢查 |
| `npm run typecheck` | 型別檢查 |
| `npm test` | 單元與 API 測試（`node:test`，不需資料庫） |
| `npm run test:bdd` | Gherkin 驗收測試（Cucumber） |
| `npm run build` | 打包（server 編譯到 `server/dist`、web 建置到 `web/dist`） |

> 預設連線：`postgres://postgres:postgres@localhost:5432/restaurant`、`redis://localhost:6379`，可用環境變數 `DATABASE_URL`、`REDIS_URL` 覆蓋（見 `.env.example`）。
> 健康檢查：`GET /api/health` 回傳 API、資料庫、Redis 狀態。

## 資料夾

```text
server/
├─ src/
│  ├─ app.ts            建立 Express（測試直接引用）
│  ├─ main.ts           啟動服務
│  ├─ shared/           設定、資料庫、Redis、權限、健康檢查
│  └─ modules/core/     domain/、routes.ts、service.ts、repository.ts、index.ts
├─ migrations/          資料表版本（只能新增，不改舊檔）
├─ scripts/             migrate、seed
└─ tests/               unit/、api/、features/
web/
└─ src/                 App.tsx、api.ts、main.tsx
```

## 架構與規則

- 規格：[`TeamB_DeepSeek/01-架構與技術.md`](../TeamB_DeepSeek/01-架構與技術.md)、[`TeamB_DeepSeek/02-專案骨架與測試環境.md`](../TeamB_DeepSeek/02-專案骨架與測試環境.md)
- 跨模組只能呼叫對方 `index.ts` 公開的函式，不可直接查對方的資料表。
- TypeScript 由 Node.js 24 直接執行（不經編譯）；改完請跑 `npm run typecheck`。
