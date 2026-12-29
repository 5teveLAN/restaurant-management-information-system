// 操作權限對應（依 uc 總表「角色與權限原則」）
// 之後各模組新增自己的操作時，在這裡加進對應角色即可。
export const OPERATION = {
  EMPLOYEE_READ: 'employee:read',
  EMPLOYEE_WRITE: 'employee:write',
};

const ROLE_OPERATIONS = {
  總部管理者: [OPERATION.EMPLOYEE_READ, OPERATION.EMPLOYEE_WRITE],
  店長: [OPERATION.EMPLOYEE_READ, OPERATION.EMPLOYEE_WRITE],
};

export function can(role, operation) {
  const operations = ROLE_OPERATIONS[role.name] ?? [];
  return operations.includes(operation);
}
