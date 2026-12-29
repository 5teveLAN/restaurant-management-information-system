import { Branch } from '../domain/Branch.js';
import { Employee } from '../domain/Employee.js';
import { Role } from '../domain/Role.js';

/**
 * 記憶體版本：與 pgRepository 同一組介面，供單元測試使用，不連資料庫。
 * add* 方法只用於測試資料準備。
 */
export function createMemoryRepository() {
  const seq = { branch: 0, role: 0, employee: 0 };
  const branches = new Map();
  const roles = new Map();
  const employees = new Map();
  const employeeRoles = [];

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
    async listEmployees({ branchId } = {}) {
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
        .map((er) => {
          const role = roles.get(er.roleId);
          return new Role({
            roleId: role.roleId,
            name: role.name,
            permissionScope: role.permissionScope,
            branchId: er.branchId,
          });
        });
    },
  };
}
