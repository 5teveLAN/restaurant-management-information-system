// E13、E16 的步驟定義：透過 HTTP 呼叫 API，使用真的 PostgreSQL。
// 每個場景建立自己的分店與資料，不清空既有資料表。
import { After, DataTable, Given, Then, When } from '@cucumber/cucumber';
import assert from 'node:assert/strict';
import type { Server } from 'node:http';
import type { Pool } from 'pg';
import { createApp } from '../../../src/app.ts';
import { createEmployeeService, createPgRepository } from '../../../src/modules/core/index.ts';
import { createPool } from '../../../src/shared/db.ts';

const STATUS: Record<string, string> = { 已送出: 'SUBMITTED', 已結帳: 'PAID', 待製作: 'PENDING' };

interface World {
  pool: Pool;
  server: Server;
  baseUrl: string;
  branchId: string;
  employeeId: string;
  menu: Map<string, string>;
  tableNumber: string;
  cart: { menuItemId: string; quantity: number; note: string }[];
  status: number;
  body: any;
  orderId: string;
  checkoutId: string;
  /** 會員與優惠券資料表屬於後面批次，這裡先記著，本批場景不使用 */
  memberFixture?: { phone: string; points: number; coupon?: [number, number] };
}

async function insertId(pool: Pool, sql: string, params: unknown[]): Promise<string> {
  const { rows } = await pool.query(sql, params);
  return String(Object.values(rows[0])[0]);
}

async function setUp(world: World): Promise<void> {
  const pool = createPool();
  world.pool = pool;
  world.menu = new Map();
  world.cart = [];

  world.branchId = await insertId(
    pool,
    `INSERT INTO branch (branch_name, branch_address, contact_phone)
     VALUES ('BDD 測試店', '測試地址', '00') RETURNING branch_id`,
    [],
  );
  await pool.query(
    `INSERT INTO role (role_name, permission_scope) VALUES ('員工', 'SELF')
     ON CONFLICT (role_name) DO NOTHING`,
  );
  world.employeeId = await insertId(
    pool,
    `INSERT INTO employee (branch_id, name, contact_info, hired_at)
     VALUES ($1, '測試員工', '00', CURRENT_DATE) RETURNING employee_id`,
    [world.branchId],
  );
  await pool.query(
    `INSERT INTO employee_role (employee_id, role_id, branch_id, effective_date)
     SELECT $1, role_id, $2, CURRENT_DATE FROM role WHERE role_name = '員工'`,
    [world.employeeId, world.branchId],
  );

  const repo = createPgRepository(pool);
  const app = createApp({
    repo,
    service: createEmployeeService(repo),
    health: async () => ({ api: 'ok', db: 'ok', redis: 'ok' }),
    db: pool,
  });
  world.server = app.listen(0);
  await new Promise<void>((resolve) => world.server.once('listening', () => resolve()));
  const address = world.server.address();
  world.baseUrl = `http://127.0.0.1:${typeof address === 'object' && address ? address.port : 0}`;
}

async function addMenuItem(world: World, name: string, price: number, available: boolean) {
  const id = await insertId(world.pool, 'INSERT INTO menu_item (item_name) VALUES ($1) RETURNING menu_item_id', [name]);
  await world.pool.query('INSERT INTO price_record (menu_item_id, price) VALUES ($1, $2)', [id, price]);
  await world.pool.query(
    `INSERT INTO branch_item_availability (branch_id, menu_item_id, availability_status)
     VALUES ($1, $2, $3)`,
    [world.branchId, id, available ? 'AVAILABLE' : 'SUSPENDED'],
  );
  world.menu.set(name, id);
}

async function seatTable(world: World, tableNumber: string) {
  await world.pool.query(
    `INSERT INTO dining_table (branch_id, table_number, capacity, table_status)
     VALUES ($1, $2, 4, 'OCCUPIED')`,
    [world.branchId, tableNumber],
  );
}

async function call(world: World, method: string, path: string, body?: unknown) {
  const res = await fetch(`${world.baseUrl}${path}`, {
    method,
    headers: { 'content-type': 'application/json', 'x-employee-id': world.employeeId },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  world.status = res.status;
  const text = await res.text();
  world.body = text.startsWith('{') || text.startsWith('[') ? JSON.parse(text) : text;
}

function expectStatus(world: World, status: number) {
  assert.equal(world.status, status, `HTTP ${world.status}：${JSON.stringify(world.body)}`);
}

After(async function (this: World) {
  if (this.server) await new Promise<void>((resolve) => this.server.close(() => resolve()));
  if (this.pool) await this.pool.end();
});

// ---------- 前置條件 ----------

Given('員工已登入本店終端', async function (this: World) {
  await setUp(this);
});

Given('員工已登入本店終端且本店已開店', async function (this: World) {
  await setUp(this);
});

Given('本店菜單有下列餐點', async function (this: World, table: DataTable) {
  for (const row of table.hashes()) {
    await addMenuItem(this, row['品名'], Number(row['單價']), row['供應狀態'] === '供應中');
  }
});

Given('桌號 {string} 已有顧客入座', async function (this: World, tableNumber: string) {
  await seatTable(this, tableNumber);
});

Given(
  '桌號 {string} 有一筆狀態為 {string} 金額 {int} 的訂單',
  async function (this: World, tableNumber: string, status: string, amount: number) {
    await seatTable(this, tableNumber);
    await addMenuItem(this, '套餐', amount, true);
    await call(this, 'POST', '/api/orders', {
      tableNumber,
      lines: [{ menuItemId: this.menu.get('套餐'), quantity: 1 }],
    });
    expectStatus(this, 201);
    assert.equal(this.body.order.status, STATUS[status]);
    this.orderId = this.body.order.orderId;
    this.tableNumber = tableNumber;
  },
);

Given('會員 {string} 狀態有效，有 {int} 點', function (this: World, phone: string, points: number) {
  this.memberFixture = { phone, points };
});

Given('會員持有滿 {int} 折 {int} 的有效優惠券', function (this: World, threshold: number, off: number) {
  assert.ok(this.memberFixture);
  this.memberFixture.coupon = [threshold, off];
});

// ---------- E13 建立訂單 ----------

When('員工為桌號 {string} 新增訂單', async function (this: World, tableNumber: string) {
  this.tableNumber = tableNumber;
  await call(this, 'GET', `/api/tables/${encodeURIComponent(tableNumber)}/menu`);
  expectStatus(this, 200);
});

function addToCart(world: World, name: string, quantity: number, note: string) {
  const menuItemId = world.menu.get(name);
  assert.ok(menuItemId, `菜單沒有 ${name}`);
  world.cart.push({ menuItemId, quantity, note });
}

When(
  '加入餐點 {string} 數量 {int} 客製需求 {string}',
  function (this: World, name: string, quantity: number, note: string) {
    addToCart(this, name, quantity, note);
  },
);

When('加入餐點 {string} 數量 {int}', function (this: World, name: string, quantity: number) {
  addToCart(this, name, quantity, '');
});

When('確認送出訂單', async function (this: World) {
  await call(this, 'POST', '/api/orders', { tableNumber: this.tableNumber, lines: this.cart });
});

Then('訂單建立成功並取得訂單編號', function (this: World) {
  expectStatus(this, 201);
  assert.match(this.body.order.orderId, /^\d+$/);
  this.orderId = this.body.order.orderId;
});

Then('訂單狀態為 {string}', async function (this: World, status: string) {
  const { rows } = await this.pool.query('SELECT order_status FROM orders WHERE order_id = $1', [this.orderId]);
  assert.equal(rows[0].order_status, STATUS[status]);
});

Then('訂單總金額為 {int}', function (this: World, total: number) {
  assert.equal(Number(this.body.order.total), total);
});

Then('建立 {int} 筆狀態為 {string} 的出餐工作', async function (this: World, count: number, status: string) {
  const { rows } = await this.pool.query(
    `SELECT kt.serving_status FROM kitchen_ticket kt
     JOIN order_line ol ON ol.order_line_id = kt.order_line_id
     WHERE ol.order_id = $1`,
    [this.orderId],
  );
  assert.equal(rows.length, count);
  for (const row of rows) assert.equal(row.serving_status, STATUS[status]);
});

Then('印出含桌號、餐點、數量與客製需求的點單', function (this: World) {
  assert.equal(this.body.printed, true);
  const slip: string = this.body.slip;
  for (const text of [this.tableNumber, '牛肉麵 x2', '不要香菜', '滷肉飯 x1']) {
    assert.ok(slip.includes(text), `點單缺少「${text}」：\n${slip}`);
  }
});

// ---------- E16 結帳 ----------

When('員工查詢該訂單', async function (this: World) {
  await call(this, 'POST', `/api/orders/${this.orderId}/checkout`);
  expectStatus(this, 200);
  this.checkoutId = this.body.checkoutId;
});

When('以現金付款，實收 {int}', async function (this: World, received: number) {
  await call(this, 'POST', `/api/checkouts/${this.checkoutId}/payment`, {
    method: 'CASH',
    amountReceived: received,
  });
});

Then('結帳完成，找零 {int}', function (this: World, change: number) {
  expectStatus(this, 200);
  assert.equal(Number(this.body.change), change);
});

Then('桌號 {string} 已釋出', async function (this: World, tableNumber: string) {
  const { rows } = await this.pool.query(
    'SELECT table_status FROM dining_table WHERE branch_id = $1 AND table_number = $2',
    [this.branchId, tableNumber],
  );
  assert.equal(rows[0].table_status, 'AVAILABLE');
});

Then('可列印收據', function (this: World) {
  assert.match(this.body.receipt.receiptNo, /^R\d+/);
  assert.ok(this.body.receipt.text.includes('420'));
});
