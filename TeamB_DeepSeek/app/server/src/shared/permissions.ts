// 操作權限對應（依 uc 總表「角色與權限原則」）
// 之後各模組新增自己的操作時，在這裡加進對應角色即可。
export const OPERATION = {
  EMPLOYEE_READ: 'employee:read',
  EMPLOYEE_WRITE: 'employee:write',
  ORDER_WRITE: 'order:write',
  CHECKOUT_WRITE: 'checkout:write',
} as const;

export type Operation = (typeof OPERATION)[keyof typeof OPERATION];

const ROLE_OPERATIONS: Record<string, Operation[]> = {
  總部管理者: [OPERATION.EMPLOYEE_READ, OPERATION.EMPLOYEE_WRITE],
  店長: [OPERATION.EMPLOYEE_READ, OPERATION.EMPLOYEE_WRITE, OPERATION.ORDER_WRITE, OPERATION.CHECKOUT_WRITE],
  員工: [OPERATION.ORDER_WRITE, OPERATION.CHECKOUT_WRITE],
};

export function can(role: { name: string }, operation: Operation): boolean {
  const operations = ROLE_OPERATIONS[role.name] ?? [];
  return operations.includes(operation);
}
