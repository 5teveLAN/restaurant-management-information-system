// 菜單模組：本批只提供點餐需要的查詢（管理功能屬 UC07、UC08）
import type { Queryable } from '../../shared/db.ts';

export interface OrderableItem {
  menuItemId: string;
  name: string;
  price: string;
}

/** 本店供應中且有現行價格的餐點 */
export async function listOrderableItems(db: Queryable, branchId: number): Promise<OrderableItem[]> {
  const { rows } = await db.query(
    `SELECT m.menu_item_id, m.item_name, p.price
     FROM branch_item_availability a
     JOIN menu_item m ON m.menu_item_id = a.menu_item_id
     JOIN LATERAL (
       SELECT price FROM price_record
       WHERE menu_item_id = m.menu_item_id
         AND effective_at <= now() AND (expires_at IS NULL OR expires_at > now())
       ORDER BY effective_at DESC LIMIT 1
     ) p ON true
     WHERE a.branch_id = $1 AND a.availability_status = 'AVAILABLE' AND m.item_status = 'ACTIVE'
     ORDER BY m.menu_item_id`,
    [branchId],
  );
  return rows.map((r) => ({ menuItemId: String(r.menu_item_id), name: r.item_name, price: r.price }));
}
