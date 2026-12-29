import type { Pool } from 'pg';
import { Branch, type BusinessStatus } from './domain/Branch.ts';
import { Employee, type EmploymentStatus } from './domain/Employee.ts';
import { Role, type PermissionScope } from './domain/Role.ts';

export interface InsertEmployeeInput {
  branchId: number;
  name: string;
  contact: string;
  hiredAt: string;
}

export interface ListEmployeesFilter {
  branchId?: number;
}

/** 資料存取介面：pgRepository（正式）與 memoryRepository（測試）都實作這組 */
export interface Repository {
  listBranches(): Promise<Branch[]>;
  getBranch(branchId: number | string): Promise<Branch | null>;
  listRoles(): Promise<Role[]>;
  getRole(roleId: number | string): Promise<Role | null>;
  listEmployees(filter?: ListEmployeesFilter): Promise<Employee[]>;
  getEmployee(employeeId: number | string): Promise<Employee | null>;
  insertEmployee(input: InsertEmployeeInput): Promise<Employee>;
  updateEmployee(employee: Employee): Promise<Employee | null>;
  listEmployeeRoles(employeeId: number | string): Promise<Role[]>;
}

type Row = Record<string, any>;

function toBranch(row: Row): Branch {
  return new Branch({
    branchId: Number(row.branch_id),
    name: row.branch_name,
    address: row.branch_address,
    phone: row.contact_phone,
    businessStatus: row.business_status as BusinessStatus,
  });
}

function toEmployee(row: Row): Employee {
  return new Employee({
    employeeId: Number(row.employee_id),
    branchId: Number(row.branch_id),
    name: row.name,
    contact: row.contact_info,
    hiredAt: row.hired_at,
    employmentStatus: row.employment_status as EmploymentStatus,
  });
}

function toRole(row: Row, branchId: number | null = null): Role {
  return new Role({
    roleId: Number(row.role_id),
    name: row.role_name,
    permissionScope: row.permission_scope as PermissionScope,
    branchId,
  });
}

/** PostgreSQL 版本：共用基礎的資料存取 */
export function createPgRepository(pool: Pool): Repository {
  return {
    async listBranches() {
      const { rows } = await pool.query('SELECT * FROM branch ORDER BY branch_id');
      return rows.map(toBranch);
    },

    async getBranch(branchId) {
      const { rows } = await pool.query('SELECT * FROM branch WHERE branch_id = $1', [branchId]);
      return rows[0] ? toBranch(rows[0]) : null;
    },

    async listRoles() {
      const { rows } = await pool.query('SELECT * FROM role ORDER BY role_id');
      return rows.map((row) => toRole(row));
    },

    async getRole(roleId) {
      const { rows } = await pool.query('SELECT * FROM role WHERE role_id = $1', [roleId]);
      return rows[0] ? toRole(rows[0]) : null;
    },

    async listEmployees({ branchId }: ListEmployeesFilter = {}) {
      if (branchId === undefined) {
        const { rows } = await pool.query('SELECT * FROM employee ORDER BY employee_id');
        return rows.map(toEmployee);
      }
      const { rows } = await pool.query(
        'SELECT * FROM employee WHERE branch_id = $1 ORDER BY employee_id',
        [branchId],
      );
      return rows.map(toEmployee);
    },

    async getEmployee(employeeId) {
      const { rows } = await pool.query('SELECT * FROM employee WHERE employee_id = $1', [employeeId]);
      return rows[0] ? toEmployee(rows[0]) : null;
    },

    async insertEmployee({ branchId, name, contact, hiredAt }: InsertEmployeeInput) {
      const { rows } = await pool.query(
        `INSERT INTO employee (branch_id, name, contact_info, hired_at)
         VALUES ($1, $2, $3, $4)
         RETURNING *`,
        [branchId, name, contact, hiredAt],
      );
      return toEmployee(rows[0]);
    },

    async updateEmployee(employee) {
      const { rows } = await pool.query(
        `UPDATE employee
         SET name = $2, contact_info = $3, employment_status = $4
         WHERE employee_id = $1
         RETURNING *`,
        [employee.employeeId, employee.name, employee.contact, employee.employmentStatus],
      );
      return rows[0] ? toEmployee(rows[0]) : null;
    },

    async listEmployeeRoles(employeeId) {
      const { rows } = await pool.query(
        `SELECT er.branch_id, r.role_id, r.role_name, r.permission_scope
         FROM employee_role er
         JOIN role r ON r.role_id = er.role_id
         WHERE er.employee_id = $1`,
        [employeeId],
      );
      return rows.map((row) => toRole(row, Number(row.branch_id)));
    },
  };
}

interface EmployeeRoleLink {
  employeeId: number;
  roleId: number;
  branchId: number;
  effectiveFrom: string | Date;
  effectiveUntil: string | Date | null;
}

export interface MemoryRepository extends Repository {
  addBranch(input: { name: string; address?: string; phone?: string }): Branch;
  addRole(input: { name: string; permissionScope: PermissionScope }): Role;
  addEmployee(input: InsertEmployeeInput): Employee;
  addEmployeeRole(input: {
    employeeId: number;
    roleId: number;
    branchId: number;
    effectiveFrom: string | Date;
    effectiveUntil?: string | Date | null;
  }): void;
}

/**
 * 記憶體版本：與 pgRepository 同一組介面，供單元測試使用，不連資料庫。
 * add* 方法只用於測試資料準備。
 */
export function createMemoryRepository(): MemoryRepository {
  const seq = { branch: 0, role: 0, employee: 0 };
  const branches = new Map<number, Branch>();
  const roles = new Map<number, Role>();
  const employees = new Map<number, Employee>();
  const employeeRoles: EmployeeRoleLink[] = [];

  return {
    // ---- 測試資料準備 ----
    addBranch({ name, address = '', phone = '' }) {
      const branch = new Branch({ branchId: ++seq.branch, name, address, phone });
      branches.set(branch.branchId, branch);
      return branch;
    },
    addRole({ name, permissionScope }) {
      const role = new Role({ roleId: ++seq.role, name, permissionScope });
      roles.set(role.roleId, role);
      return role;
    },
    addEmployee({ branchId, name, contact, hiredAt }) {
      const employee = new Employee({
        employeeId: ++seq.employee,
        branchId,
        name,
        contact,
        hiredAt,
      });
      employees.set(employee.employeeId, employee);
      return employee;
    },
    addEmployeeRole({ employeeId, roleId, branchId, effectiveFrom, effectiveUntil = null }) {
      employeeRoles.push({ employeeId, roleId, branchId, effectiveFrom, effectiveUntil });
    },

    // ---- 與 pgRepository 相同的介面 ----
    async listBranches() {
      return [...branches.values()].map((b) => new Branch(b.toJSON()));
    },
    async getBranch(branchId) {
      const branch = branches.get(Number(branchId));
      return branch ? new Branch(branch.toJSON()) : null;
    },
    async listRoles() {
      return [...roles.values()].map(
        (r) => new Role({ roleId: r.roleId, name: r.name, permissionScope: r.permissionScope }),
      );
    },
    async getRole(roleId) {
      const role = roles.get(Number(roleId));
      return role
        ? new Role({ roleId: role.roleId, name: role.name, permissionScope: role.permissionScope })
        : null;
    },
    async listEmployees({ branchId }: ListEmployeesFilter = {}) {
      return [...employees.values()]
        .filter((e) => branchId === undefined || e.branchId === Number(branchId))
        .map((e) => new Employee(e.toJSON()));
    },
    async getEmployee(employeeId) {
      const employee = employees.get(Number(employeeId));
      return employee ? new Employee(employee.toJSON()) : null;
    },
    async insertEmployee({ branchId, name, contact, hiredAt }) {
      const employee = new Employee({
        employeeId: ++seq.employee,
        branchId,
        name,
        contact,
        hiredAt,
      });
      employees.set(employee.employeeId, employee);
      return new Employee(employee.toJSON());
    },
    async updateEmployee(employee) {
      const existing = employees.get(employee.employeeId);
      if (!existing) return null;
      existing.updateEmployeeInfo(employee.name, employee.contact);
      existing.employmentStatus = employee.employmentStatus;
      return new Employee(existing.toJSON());
    },
    async listEmployeeRoles(employeeId) {
      return employeeRoles
        .filter((er) => er.employeeId === Number(employeeId))
        .flatMap((er) => {
          const role = roles.get(er.roleId);
          if (!role) return [];
          return [
            new Role({
              roleId: role.roleId,
              name: role.name,
              permissionScope: role.permissionScope,
              branchId: er.branchId,
            }),
          ];
        });
    },
  };
}
