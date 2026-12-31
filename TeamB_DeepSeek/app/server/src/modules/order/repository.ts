import type { Queryable } from '../../shared/db.ts';

export interface NewLine {
  menuItemId: string;
  name: string;
  unitPrice: string;
  quantity: number;
  note: string;
}

export async function hasOpenOrder(db: Queryable, diningTableId: string): Promise<boolean> {
  const { rows } = await db.query(
    `SELECT 1 FROM orders WHERE dining_table_id = $1 AND order_status = 'SUBMITTED'`,
    [diningTableId],
  );
  return rows.length > 0;
}

export async function insertOrder(db: Queryable, branchId: number, diningTableId: string): Promise<string> {
  const { rows } = await db.query(
    'INSERT INTO orders (branch_id, dining_table_id) VALUES ($1, $2) RETURNING order_id',
    [branchId, diningTableId],
  );
  return String(rows[0].order_id);
}

/** 新增訂單明細與對應的出餐工作 */
export async function insertLine(db: Queryable, orderId: string, line: NewLine): Promise<void> {
  const { rows } = await db.query(
    `INSERT INTO order_line
       (order_id, menu_item_id, item_name_snapshot, ordered_unit_price, quantity, customization_request)
     VALUES ($1, $2, $3, $4, $5, $6) RETURNING order_line_id`,
    [orderId, line.menuItemId, line.name, line.unitPrice, line.quantity, line.note],
  );
  await db.query('INSERT INTO kitchen_ticket (order_line_id) VALUES ($1)', [rows[0].order_line_id]);
}

export async function findOrder(db: Queryable, branchId: number, orderId: string, { lock = false } = {}) {
  const { rows } = await db.query(
    `SELECT o.order_id, o.order_status, o.dining_table_id, t.table_number
     FROM orders o LEFT JOIN dining_table t ON t.dining_table_id = o.dining_table_id
     WHERE o.order_id = $1 AND o.branch_id = $2${lock ? ' FOR UPDATE OF o' : ''}`,
    [orderId, branchId],
  );
  return rows[0] as
    | { order_id: string; order_status: string; dining_table_id: string | null; table_number: string | null }
    | undefined;
}

export async function listLines(db: Queryable, orderId: string) {
  const { rows } = await db.query('SELECT * FROM order_line WHERE order_id = $1 ORDER BY order_line_id', [orderId]);
  return rows.map((r) => ({
    name: r.item_name_snapshot as string,
    unitPrice: r.ordered_unit_price as string,
    quantity: Number(r.quantity),
    note: r.customization_request as string,
  }));
}

/** 一張訂單只有一筆結帳紀錄：未完成的沿用並更新金額 */
export async function upsertCheckout(db: Queryable, orderId: string, subtotal: string): Promise<string> {
  const { rows } = await db.query(
    `INSERT INTO checkout (order_id, subtotal, amount_due) VALUES ($1, $2, $2)
     ON CONFLICT (order_id) DO UPDATE SET subtotal = EXCLUDED.subtotal, amount_due = EXCLUDED.amount_due
     RETURNING checkout_id`,
    [orderId, subtotal],
  );
  return String(rows[0].checkout_id);
}

export async function findCheckout(db: Queryable, checkoutId: string) {
  const { rows } = await db.query('SELECT order_id, amount_due FROM checkout WHERE checkout_id = $1', [checkoutId]);
  return rows[0] as { order_id: string; amount_due: string } | undefined;
}

/** 記錄現金付款、收據，並把訂單改為已結帳 */
export async function completeCashCheckout(
  db: Queryable,
  { checkoutId, orderId, amount }: { checkoutId: string; orderId: string; amount: string },
): Promise<string> {
  const payment = await db.query(
    `INSERT INTO payment (checkout_id, payment_method, payment_amount, transaction_status)
     VALUES ($1, 'CASH', $2, 'SUCCESS') RETURNING payment_id`,
    [checkoutId, amount],
  );
  const paymentId = String(payment.rows[0].payment_id);
  const receiptNo = `R${paymentId.padStart(8, '0')}`;
  await db.query('INSERT INTO payment_receipt (payment_id, receipt_no) VALUES ($1, $2)', [paymentId, receiptNo]);
  await db.query('UPDATE checkout SET amount_paid = $2, checkout_time = now() WHERE checkout_id = $1', [
    checkoutId,
    amount,
  ]);
  await db.query(`UPDATE orders SET order_status = 'PAID' WHERE order_id = $1`, [orderId]);
  return receiptNo;
}
