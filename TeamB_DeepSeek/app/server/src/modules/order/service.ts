import type { Pool } from 'pg';
import { withTransaction, type Queryable } from '../../shared/db.ts';
import { OPERATION, type Operation } from '../../shared/permissions.ts';
import { ServiceError, type Actor } from '../core/index.ts';
import { listOrderableItems } from '../menu/index.ts';
import { findTable, listTables, releaseTable, type DiningTable } from '../reservation/index.ts';
import { fromCents, toCents } from './money.ts';
import * as repo from './repository.ts';

/** 點單印表機。失敗時丟出例外，訂單仍保留 */
export type Printer = (slip: string) => Promise<void>;

export interface OrderInput {
  tableNumber?: unknown;
  lines?: unknown;
}

function assertCan(actor: Actor, operation: Operation): void {
  if (!actor.roles.some((role) => role.branchId === actor.branchId && role.checkPermission(operation))) {
    throw new ServiceError(403, '沒有權限執行此操作');
  }
}

function assertId(id: string, message: string): void {
  if (!/^\d{1,18}$/.test(id)) throw new ServiceError(404, message);
}

function parseLines(lines: unknown): { menuItemId: string; quantity: number; note: string }[] {
  if (!Array.isArray(lines) || lines.length === 0) throw new ServiceError(400, '尚未選擇餐點');
  return lines.map((line: any) => {
    const quantity = line?.quantity;
    if (!Number.isInteger(quantity) || quantity <= 0 || quantity > 999) throw new ServiceError(400, '數量不合法');
    return { menuItemId: String(line.menuItemId), quantity, note: String(line.note ?? '').slice(0, 200) };
  });
}

async function loadOrderableTable(db: Queryable, branchId: number, tableNumber: string, lock = false) {
  const table: DiningTable | null = await findTable(db, branchId, tableNumber, { lock });
  if (!table) throw new ServiceError(404, '桌號不存在');
  if (table.status !== 'OCCUPIED') throw new ServiceError(409, '該桌尚未入座');
  if (await repo.hasOpenOrder(db, table.diningTableId)) {
    throw new ServiceError(409, '該桌已有未結帳訂單，加點請用修改訂單');
  }
  return table;
}

async function loadOrderView(db: Queryable, branchId: number, orderId: string) {
  const order = await repo.findOrder(db, branchId, orderId);
  if (!order) throw new ServiceError(404, '查無訂單');
  const lines = (await repo.listLines(db, orderId)).map((line) => ({
    ...line,
    unitPrice: fromCents(toCents(line.unitPrice)),
    amount: fromCents(toCents(line.unitPrice) * line.quantity),
  }));
  const total = fromCents(lines.reduce((sum, line) => sum + toCents(line.amount), 0));
  return { orderId, status: order.order_status, tableNumber: order.table_number, lines, total };
}

type OrderView = Awaited<ReturnType<typeof loadOrderView>>;

function orderSlip(order: OrderView): string {
  const lines = order.lines.map((l) => `${l.name} x${l.quantity}${l.note ? `（${l.note}）` : ''}`);
  return [`點單  訂單 ${order.orderId}  桌號 ${order.tableNumber}`, ...lines].join('\n');
}

function receiptText(order: OrderView, receiptNo: string, received: string, change: string): string {
  const lines = order.lines.map((l) => `${l.name} x${l.quantity}  ${l.amount}`);
  return [
    `收據 ${receiptNo}`,
    `訂單 ${order.orderId}  桌號 ${order.tableNumber}`,
    ...lines,
    `應付 ${order.total}  實收 ${received}  找零 ${change}`,
  ].join('\n');
}

export function createOrderService(pool: Pool, printer: Printer) {
  return {
    async listTables(actor: Actor) {
      assertCan(actor, OPERATION.ORDER_WRITE);
      return listTables(pool, actor.branchId);
    },

    /** E13 SD-1：確認桌位後回傳本店供應中菜單 */
    async menuForTable(actor: Actor, tableNumber: string) {
      assertCan(actor, OPERATION.ORDER_WRITE);
      await loadOrderableTable(pool, actor.branchId, tableNumber);
      return listOrderableItems(pool, actor.branchId);
    },

    /** E13 SD-3：建立訂單、明細、出餐工作，再列印點單 */
    async createOrder(actor: Actor, input: OrderInput) {
      assertCan(actor, OPERATION.ORDER_WRITE);
      const lines = parseLines(input.lines);
      const order = await withTransaction(pool, async (db) => {
        const table = await loadOrderableTable(db, actor.branchId, String(input.tableNumber ?? ''), true);
        const menu = new Map((await listOrderableItems(db, actor.branchId)).map((i) => [i.menuItemId, i]));
        const orderId = await repo.insertOrder(db, actor.branchId, table.diningTableId);
        for (const line of lines) {
          const item = menu.get(line.menuItemId);
          if (!item) throw new ServiceError(409, '餐點暫停售賣');
          await repo.insertLine(db, orderId, { ...line, name: item.name, unitPrice: item.price });
        }
        return loadOrderView(db, actor.branchId, orderId);
      });

      const slip = orderSlip(order);
      let printed = true;
      try {
        await printer(slip);
      } catch (err) {
        console.error('點單列印失敗', err);
        printed = false;
      }
      return { order, slip, printed };
    },

    /** E16 SD-1：查詢訂單並建立（或沿用）結帳紀錄 */
    async startCheckout(actor: Actor, orderId: string) {
      assertCan(actor, OPERATION.CHECKOUT_WRITE);
      assertId(orderId, '查無訂單');
      return withTransaction(pool, async (db) => {
        const found = await repo.findOrder(db, actor.branchId, orderId, { lock: true });
        if (!found) throw new ServiceError(404, '查無訂單');
        if (found.order_status !== 'SUBMITTED') throw new ServiceError(409, '此訂單無法結帳');
        const order = await loadOrderView(db, actor.branchId, orderId);
        const checkoutId = await repo.upsertCheckout(db, orderId, order.total);
        return { checkoutId, order, amountDue: order.total };
      });
    },

    /** E16 SD-4、SD-5（本批只有現金） */
    async pay(actor: Actor, checkoutId: string, input: { method?: unknown; amountReceived?: unknown }) {
      assertCan(actor, OPERATION.CHECKOUT_WRITE);
      assertId(checkoutId, '查無結帳紀錄');
      if (input.method !== 'CASH') throw new ServiceError(400, '目前只支援現金付款');
      let received: number;
      try {
        received = toCents(String(input.amountReceived));
      } catch {
        throw new ServiceError(400, '實收金額格式錯誤');
      }

      return withTransaction(pool, async (db) => {
        const checkout = await repo.findCheckout(db, checkoutId);
        const orderId = String(checkout?.order_id ?? '');
        // 鎖住訂單：同一張單同時送出兩次付款，只有一次會成功
        const found = checkout && (await repo.findOrder(db, actor.branchId, orderId, { lock: true }));
        if (!checkout || !found) throw new ServiceError(404, '查無結帳紀錄');
        if (found.order_status !== 'SUBMITTED') throw new ServiceError(409, '此訂單無法結帳');

        const due = toCents(checkout.amount_due);
        if (received < due) throw new ServiceError(400, '實收金額不足');

        const receiptNo = await repo.completeCashCheckout(db, { checkoutId, orderId, amount: fromCents(due) });
        if (found.dining_table_id) await releaseTable(db, String(found.dining_table_id));
        const order = await loadOrderView(db, actor.branchId, orderId);
        const change = fromCents(received - due);
        return {
          order,
          change,
          receipt: { receiptNo, text: receiptText(order, receiptNo, fromCents(received), change) },
        };
      });
    },
  };
}

export type OrderService = ReturnType<typeof createOrderService>;
