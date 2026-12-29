import { Branch } from '../domain/Branch.js';
import { Employee } from '../domain/Employee.js';
import { Role } from '../domain/Role.js';

function toBranch(row) {
  return new Branch({
    branchId: row.branch_id,
    name: row.branch_name,
    address: row.branch_address,
    phone: row.contact_phone,
    businessStatus: row.business_status,
  });
}

function toEmployee(row) {
  return new Employee({
    employeeId: Number(row.employee_id),
    branchId: Number(row.branch_id),
    name: row.name,
    contact: row.contact_info,
    hiredAt: row.hired_at,
    employmentStatus: row.employment_status,
  });
}

/** PostgreSQL 版本：共用基礎的資料存取 */
export function createPgRepository(pool) {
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
      return rows.map(
        (row) => new Role({ roleId: Number(row.role_id), name: row.role_name, permissionScope: row.permission_scope }),
      );
    },

    async getRole(roleId) {
      const { rows } = await pool.query('SELECT * FROM role WHERE role_id = $1', [roleId]);
      if (!rows[0]) return null;
      return new Role({
        roleId: Number(rows[0].role_id),
        name: rows[0].role_name,
        permissionScope: rows[0].permission_scope,
      });
    },

    async listEmployees({ branchId } = {}) {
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

    async insertEmployee({ branchId, name, contact, hiredAt }) {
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
      return rows.map(
        (row) =>
          new Role({
            roleId: Number(row.role_id),
            name: row.role_name,
            permissionScope: row.permission_scope,
            branchId: Number(row.branch_id),
          }),
      );
    },
  };
}
