-- ============================================================
-- 訂單結帳第一批（E13、E16 現金結帳）
-- 依 ERD-02（D020、D022、D023）、ERD-03（D026、D030、D031、D033–D035、D037）
-- 本批未建：菜單、分類、異動紀錄、金流交易、會員與優惠券
-- ============================================================

CREATE TABLE IF NOT EXISTS menu_item (
  menu_item_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  item_name    VARCHAR(100) NOT NULL,
  item_status  VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE'
);

CREATE TABLE IF NOT EXISTS price_record (
  price_record_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  menu_item_id    BIGINT        NOT NULL REFERENCES menu_item(menu_item_id),
  price           NUMERIC(10,2) NOT NULL CHECK (price >= 0),
  effective_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
  expires_at      TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS branch_item_availability (
  availability_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_id           BIGINT      NOT NULL REFERENCES branch(branch_id),
  menu_item_id        BIGINT      NOT NULL REFERENCES menu_item(menu_item_id),
  availability_status VARCHAR(20) NOT NULL,
  updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (branch_id, menu_item_id)
);

CREATE TABLE IF NOT EXISTS dining_table (
  dining_table_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_id       BIGINT      NOT NULL REFERENCES branch(branch_id),
  table_number    VARCHAR(10) NOT NULL,
  capacity        INTEGER     NOT NULL CHECK (capacity > 0),
  table_status    VARCHAR(20) NOT NULL DEFAULT 'AVAILABLE',
  UNIQUE (branch_id, table_number)
);

-- order 是 SQL 保留字，故用 orders
CREATE TABLE IF NOT EXISTS orders (
  order_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_id       BIGINT      NOT NULL REFERENCES branch(branch_id),
  dining_table_id BIGINT      REFERENCES dining_table(dining_table_id),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  order_status    VARCHAR(20) NOT NULL DEFAULT 'SUBMITTED'
                  CHECK (order_status IN ('SUBMITTED', 'PAID', 'CANCELLED'))
);
-- 一桌只能有一張未結帳訂單
CREATE UNIQUE INDEX IF NOT EXISTS uq_orders_open_table
  ON orders(dining_table_id) WHERE order_status = 'SUBMITTED';

CREATE TABLE IF NOT EXISTS order_line (
  order_line_id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_id              BIGINT        NOT NULL REFERENCES orders(order_id),
  menu_item_id          BIGINT        NOT NULL REFERENCES menu_item(menu_item_id),
  item_name_snapshot    VARCHAR(100)  NOT NULL,
  ordered_unit_price    NUMERIC(10,2) NOT NULL,
  quantity              NUMERIC(10,2) NOT NULL CHECK (quantity > 0),
  customization_request TEXT          NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS kitchen_ticket (
  kitchen_ticket_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_line_id     BIGINT      NOT NULL UNIQUE REFERENCES order_line(order_line_id),
  serving_status    VARCHAR(20) NOT NULL DEFAULT 'PENDING',
  started_at        TIMESTAMPTZ,
  completed_at      TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS checkout (
  checkout_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_id        BIGINT        NOT NULL UNIQUE REFERENCES orders(order_id),
  subtotal        NUMERIC(10,2) NOT NULL,
  discount_amount NUMERIC(10,2) NOT NULL DEFAULT 0,
  amount_due      NUMERIC(10,2) NOT NULL,
  amount_paid     NUMERIC(10,2),
  checkout_time   TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS payment (
  payment_id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  checkout_id        BIGINT        NOT NULL REFERENCES checkout(checkout_id),
  payment_method     VARCHAR(20)   NOT NULL,
  payment_amount     NUMERIC(10,2) NOT NULL,
  transaction_status VARCHAR(20)   NOT NULL,
  transaction_time   TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS payment_receipt (
  receipt_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  payment_id   BIGINT      NOT NULL UNIQUE REFERENCES payment(payment_id),
  receipt_no   VARCHAR(30) NOT NULL UNIQUE,
  receipt_type VARCHAR(20) NOT NULL DEFAULT 'RECEIPT',
  issued_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
