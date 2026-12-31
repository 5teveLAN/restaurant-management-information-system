-- ============================================================
-- 共用基礎種子資料（開發用）
-- 角色權限範圍對應 uc 總表「角色與權限原則」
-- ============================================================
BEGIN;

INSERT INTO head_office (head_office_name) VALUES ('總部');

INSERT INTO branch (branch_name, branch_address, contact_phone) VALUES
  ('台北信義店', '台北市信義區信義路五段 7 號', '02-2720-0001'),
  ('台中公益店', '台中市西區公益路 100 號',     '04-2300-0002');

INSERT INTO role (role_name, permission_scope) VALUES
  ('總部管理者', 'ALL'),
  ('店長',       'BRANCH'),
  ('員工',       'SELF'),
  ('客人',       'SELF'),
  ('股東',       'OVERALL_READ'),
  ('供應商',     'SUPPLIER');

-- 兩個分店各一位店長、一位員工
INSERT INTO employee (branch_id, name, contact_info, hired_at)
SELECT b.branch_id, v.name, v.contact, v.hired_at
FROM branch b
CROSS JOIN (VALUES
  ('王小明', '0912-000-001', DATE '2024-01-01'),
  ('陳小華', '0912-000-002', DATE '2025-06-01')
) AS v(name, contact, hired_at)
WHERE b.branch_name = '台北信義店';

INSERT INTO employee (branch_id, name, contact_info, hired_at)
SELECT b.branch_id, v.name, v.contact, v.hired_at
FROM branch b
CROSS JOIN (VALUES
  ('林小美', '0912-000-003', DATE '2024-03-01'),
  ('張小強', '0912-000-004', DATE '2025-09-01')
) AS v(name, contact, hired_at)
WHERE b.branch_name = '台中公益店';

-- 每位員工的第一位指派為店長（負責人自己），第二位為員工
INSERT INTO employee_role (employee_id, role_id, branch_id, effective_date)
SELECT e.employee_id, r.role_id, e.branch_id, e.hired_at
FROM employee e
JOIN role r ON r.role_name = CASE
  WHEN e.name IN ('王小明', '林小美') THEN '店長'
  ELSE '員工'
END;

-- 菜單與桌位（點餐結帳開發用）
WITH items AS (
  INSERT INTO menu_item (item_name) VALUES ('牛肉麵'), ('滷肉飯'), ('酸梅湯')
  RETURNING menu_item_id, item_name
), prices AS (
  INSERT INTO price_record (menu_item_id, price)
  SELECT menu_item_id, CASE item_name WHEN '牛肉麵' THEN 180 WHEN '滷肉飯' THEN 60 ELSE 40 END FROM items
)
INSERT INTO branch_item_availability (branch_id, menu_item_id, availability_status)
SELECT b.branch_id, i.menu_item_id, CASE i.item_name WHEN '酸梅湯' THEN 'SUSPENDED' ELSE 'AVAILABLE' END
FROM branch b CROSS JOIN items i;

INSERT INTO dining_table (branch_id, table_number, capacity, table_status)
SELECT b.branch_id, v.number, 4, v.status
FROM branch b
CROSS JOIN (VALUES ('A1', 'OCCUPIED'), ('A2', 'OCCUPIED'), ('B1', 'AVAILABLE')) AS v(number, status);

COMMIT;
