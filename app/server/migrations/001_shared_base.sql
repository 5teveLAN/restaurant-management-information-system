-- ============================================================
-- 共用基礎資料表：總部、分店、員工、角色權限
-- 對應 ERD-01 之 D001–D005（3 系統分析與設計/erd/ERD-01-組織人員排班.md）
-- ============================================================

-- D001 HeadOffice 總部
CREATE TABLE IF NOT EXISTS head_office (
  head_office_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  head_office_name VARCHAR(100) NOT NULL
);

-- D002 Branch 分店
CREATE TABLE IF NOT EXISTS branch (
  branch_id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_name     VARCHAR(100) NOT NULL,
  branch_address  VARCHAR(200) NOT NULL,
  contact_phone   VARCHAR(30)  NOT NULL,
  business_status VARCHAR(20)  NOT NULL DEFAULT 'OPEN'
);

-- D003 Employee 員工
CREATE TABLE IF NOT EXISTS employee (
  employee_id       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch_id         BIGINT       NOT NULL REFERENCES branch(branch_id),
  name              VARCHAR(100) NOT NULL,
  contact_info      VARCHAR(100) NOT NULL,
  hired_at          DATE         NOT NULL,
  employment_status VARCHAR(20)  NOT NULL DEFAULT 'EMPLOYED'
);
CREATE INDEX IF NOT EXISTS idx_employee_branch ON employee(branch_id);

-- D004 Role 角色
CREATE TABLE IF NOT EXISTS role (
  role_id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  role_name        VARCHAR(50) NOT NULL UNIQUE,
  permission_scope TEXT        NOT NULL
);

-- D005 EmployeeRole 員工角色（多對多，分店範圍、有效期間）
CREATE TABLE IF NOT EXISTS employee_role (
  employee_id    BIGINT NOT NULL REFERENCES employee(employee_id),
  role_id        BIGINT NOT NULL REFERENCES role(role_id),
  branch_id      BIGINT NOT NULL REFERENCES branch(branch_id),
  effective_date DATE   NOT NULL,
  expiry_date    DATE,
  PRIMARY KEY (employee_id, role_id, branch_id)
);
CREATE INDEX IF NOT EXISTS idx_employee_role_employee ON employee_role(employee_id);
