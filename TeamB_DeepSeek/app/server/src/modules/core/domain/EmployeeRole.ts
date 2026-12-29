import type { Role } from './Role.ts';

/** 日期轉為可比較的 YYYY-MM-DD 字串 */
function toDateString(value: string | Date): string {
  if (value instanceof Date) return value.toISOString().slice(0, 10);
  return String(value).slice(0, 10);
}

export interface EmployeeRoleProps {
  employeeId: number;
  roleId: number;
  branchId: number;
  effectiveFrom: string | Date;
  effectiveUntil?: string | Date | null;
  role?: Role | null;
}

/** D005 EmployeeRole 員工角色（分店範圍、有效期間） */
export class EmployeeRole {
  employeeId: number;
  roleId: number;
  branchId: number;
  effectiveFrom: string;
  effectiveUntil: string | null;
  role: Role | null;

  constructor({
    employeeId,
    roleId,
    branchId,
    effectiveFrom,
    effectiveUntil = null,
    role = null,
  }: EmployeeRoleProps) {
    this.employeeId = employeeId;
    this.roleId = roleId;
    this.branchId = branchId;
    this.effectiveFrom = toDateString(effectiveFrom);
    this.effectiveUntil = effectiveUntil ? toDateString(effectiveUntil) : null;
    this.role = role;
  }

  isValidOn(date: string | Date): boolean {
    const d = toDateString(date);
    if (d < this.effectiveFrom) return false;
    if (this.effectiveUntil && d > this.effectiveUntil) return false;
    return true;
  }

  hasBranchRole(branchId: number | string, date: string | Date): boolean {
    return Number(branchId) === Number(this.branchId) && this.isValidOn(date);
  }
}
