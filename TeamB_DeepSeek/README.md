# 共用基礎（Team B）

餐廳管理資訊系統的共同底座：**總部、分店、員工、角色權限**，以及員工資料的兩個使用案例（UC01、UC02）。

- 規格來源：ERD-01（D001–D005）、CD-01（D001–D005）、uc 總表 UC01–UC02
- 技術：Node.js（JavaScript、ESM）＋ Express＋ PostgreSQL；測試用 `node:test`，不需資料庫（用記憶體版資料存取）
- 對應的 [[PLAN]] 工作事項：第一天「共用 class 介面與資料表」

## 怎麼跑

```bash
# 1. 裝套件
npm install

# 2. 起資料庫（Docker）
docker compose up -d

# 3. 建表 + 種子資料
npm run migrate
npm run seed

# 4. 起服務（預設 http://localhost:3000）
npm start

# 跑測試
npm test
```

> 連線字串預設 `postgres://postgres:postgres@localhost:5432/restaurant`（可用環境變數 `DATABASE_URL` 覆蓋）。
> `docker compose down` 關容器；要清掉資料可加 `-v`。

## 資料表（對照 ERD-01）

| 表 | 實體 | 說明 |
|---|---|---|
| `head_office` | D001 HeadOffice | 總部 |
| `branch` | D002 Branch | 分店 |
| `employee` | D003 Employee | 員工（分店、姓名、聯絡方式、到職日、在職狀態） |
| `role` | D004 Role | 角色與權限範圍（`ALL`／`BRANCH`／`SELF`／`OVERALL_READ`／`SUPPLIER`） |
| `employee_role` | D005 EmployeeRole | 員工角色（分店範圍、有效期間） |

建表檔：`db/migrations/001_shared_base.sql`，種子資料：`db/seed.sql`

## 共用類別（對照 CD-01）

- `src/domain/HeadOffice.js`：總部（`updateHeadOfficeName`）
- `src/domain/Branch.js`：分店（`openBranch`、`closeBranch`、`updateBranchInfo`）
- `src/domain/Employee.js`：員工（`updateEmployeeInfo`、`resign`、`rehire`、`isEmployed`）
- `src/domain/Role.js`：角色（`checkPermission`、`getPermissionScope`）
- `src/domain/EmployeeRole.js`：員工角色（`isValidOn`、`hasBranchRole`）
- `src/permissions.js`：操作 → 角色對照表；其他模組要用新權限時在 `ROLE_OPERATIONS` 加上去

## API

目前用請求標頭 `x-employee-id` 代表操作者（之後换成正式登入驗證）。

| 方法 | 路徑 | 對應 UC | 說明 |
|---|---|---|---|
| GET | `/api/employees` | UC01 | 查詢員工資料（店長只看本店；可加 `?branchId=`） |
| GET | `/api/employees/:id` | UC01 | 查詢單一員工 |
| POST | `/api/employees` | UC02 | 新增員工（店長自動歸本店） |
| PATCH | `/api/employees/:id` | UC02 | 修改姓名、聯絡方式或狀態 |
| DELETE | `/api/employees/:id` | UC02 | 停用（離職）員工 |
| GET | `/health` | — | 健康檢查 |

權限規則：
- 店長（權限範圍 `BRANCH`）：只能看／改本店員工，查他店回 403
- 總部管理者（權限範圍 `ALL`）：看／改所有分店
- 員工（權限範圍 `SELF`）：沒有員工資料權限，回 403

例：

```bash
curl -H 'x-employee-id: 1' http://localhost:3000/api/employees
```

## 目錄

```
src/
  domain/          共用類別（照 CD-01）
  repositories/    資料存取（pgRepository 正式、memoryRepository 測試）
  services/        業務規則：employeeService（UC01、UC02）
  routes/          API 路由
  permissions.js   角色權限對照
  app.js / index.js
db/
  migrations/      建表 SQL
  seed.sql         開發用種子資料
scripts/           migrate、seed
test/              測試
```

## 之後接手的人請注意

- 共用資料表或共用類別的欄位要改，先跟大家講（共用 class 的主人：分店、員工 → A；會員、桌位、排班 → B）
- 身分驗證現在是先用標頭頂著，正式登入做好後換掉 `src/routes/employeeRoutes.js` 的解析那段即可
