import { OPERATION } from '../permissions.js';

export class ServiceError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

/**
 * 員工資料服務：UC01 查詢員工資料、UC02 編輯員工資料
 * actor = { employeeId, branchId, roles: Role[]（含 branchId） }
 */
export function createEmployeeService(repo) {
  function assertCan(actor, operation) {
    const allowed = (actor.roles ?? []).some((role) => role.checkPermission(operation));
    if (!allowed) throw new ServiceError(403, '沒有權限執行此操作');
  }

  /** 回傳可操作的分店集合；null 表示全部 */
  function allowedBranchIds(actor) {
    if ((actor.roles ?? []).some((role) => role.getPermissionScope() === 'ALL')) return null;
    const ids = new Set();
    for (const role of actor.roles ?? []) {
      if (role.branchId != null) ids.add(Number(role.branchId));
    }
    return ids;
  }

  function assertBranchAllowed(actor, branchId) {
    const allowed = allowedBranchIds(actor);
    if (allowed === null) return;
    if (!allowed.has(Number(branchId))) throw new ServiceError(403, '只能操作本店資料');
  }

  async function loadEmployee(actor, employeeId) {
    const employee = await repo.getEmployee(employeeId);
    if (!employee) throw new ServiceError(404, '查無員工');
    assertBranchAllowed(actor, employee.branchId);
    return employee;
  }

  // ---- UC01 查詢員工資料 ----
  async function listEmployees(actor, { branchId } = {}) {
    assertCan(actor, OPERATION.EMPLOYEE_READ);
    const allowed = allowedBranchIds(actor);

    if (allowed === null) {
      return repo.listEmployees({ branchId });
    }
    if (branchId !== undefined) {
      assertBranchAllowed(actor, branchId);
      return repo.listEmployees({ branchId: Number(branchId) });
    }
    const result = [];
    for (const id of allowed) {
      result.push(...(await repo.listEmployees({ branchId: id })));
    }
    return result;
  }

  async function getEmployee(actor, employeeId) {
    assertCan(actor, OPERATION.EMPLOYEE_READ);
    return loadEmployee(actor, employeeId);
  }

  // ---- UC02 編輯員工資料 ----
  async function createEmployee(actor, data = {}) {
    assertCan(actor, OPERATION.EMPLOYEE_WRITE);
    const { name, contact, hiredAt } = data;
    if (!name || !contact || !hiredAt) {
      throw new ServiceError(400, '缺少必填欄位（姓名、聯絡方式、到職日期）');
    }

    let branchId = data.branchId;
    if (branchId === undefined || branchId === null) {
      if (allowedBranchIds(actor) === null) throw new ServiceError(400, '請指定所屬分店');
      branchId = actor.branchId;
    }
    assertBranchAllowed(actor, branchId);

    return repo.insertEmployee({ branchId: Number(branchId), name, contact, hiredAt });
  }

  async function updateEmployee(actor, employeeId, data = {}) {
    assertCan(actor, OPERATION.EMPLOYEE_WRITE);
    const employee = await loadEmployee(actor, employeeId);

    if (data.name === undefined && data.contact === undefined && data.employmentStatus === undefined) {
      throw new ServiceError(400, '沒有要更新的欄位');
    }
    if (data.name !== undefined || data.contact !== undefined) {
      employee.updateEmployeeInfo(data.name, data.contact);
    }
    if (data.employmentStatus === 'RESIGNED') employee.resign();
    else if (data.employmentStatus === 'EMPLOYED') employee.rehire();

    return repo.updateEmployee(employee);
  }

  async function deactivateEmployee(actor, employeeId) {
    assertCan(actor, OPERATION.EMPLOYEE_WRITE);
    const employee = await loadEmployee(actor, employeeId);
    employee.resign();
    return repo.updateEmployee(employee);
  }

  return {
    listEmployees,
    getEmployee,
    createEmployee,
    updateEmployee,
    deactivateEmployee,
  };
}
