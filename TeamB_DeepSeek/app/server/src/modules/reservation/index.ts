// 桌位（D026）：本批只提供查詢與釋出（入座安排屬 UC30、UC31）
import type { Queryable } from '../../shared/db.ts';

export interface DiningTable {
  diningTableId: string;
  tableNumber: string;
  status: string;
}

function toTable(r: any): DiningTable {
  return { diningTableId: String(r.dining_table_id), tableNumber: r.table_number, status: r.table_status };
}

export async function listTables(db: Queryable, branchId: number): Promise<DiningTable[]> {
  const { rows } = await db.query('SELECT * FROM dining_table WHERE branch_id = $1 ORDER BY table_number', [branchId]);
  return rows.map(toTable);
}

/** lock = true 時鎖住該桌直到交易結束，避免同桌同時開兩張單 */
export async function findTable(
  db: Queryable,
  branchId: number,
  tableNumber: string,
  { lock = false } = {},
): Promise<DiningTable | null> {
  const { rows } = await db.query(
    `SELECT * FROM dining_table WHERE branch_id = $1 AND table_number = $2${lock ? ' FOR UPDATE' : ''}`,
    [branchId, tableNumber],
  );
  return rows[0] ? toTable(rows[0]) : null;
}

export async function releaseTable(db: Queryable, diningTableId: string): Promise<void> {
  await db.query(`UPDATE dining_table SET table_status = 'AVAILABLE' WHERE dining_table_id = $1`, [diningTableId]);
}
