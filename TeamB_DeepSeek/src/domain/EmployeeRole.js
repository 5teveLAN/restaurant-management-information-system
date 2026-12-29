/** 日期轉為可比較的 YYYY-MM-DD 字串 */
function toDateString(value) {
  if (value instanceof Date) return value.toISOString().slice(0, 10);
  return String(value).slice(0, 10);
}

/** D005 EmployeeRole 員工角色（分店範圍、有效期間） */
export class EmployeeRole {
  constructor({ employeeId, roleId, branchId, effectiveFrom, effectiveUntil = null, role = null }) {
    this.employeeId = employeeId;
    this.roleId = roleId;
    this.branchId = branchId;
    this.effectiveFrom = toDateString(effectiveFrom);
    this.effectiveUntil = effectiveUntil ? toDateString(effectiveUntil) : null;
    this.role = role;
  }

  isValidOn(date) {
    const d = toDateString(date);
    if (d < this.effectiveFrom) return false;
    if (this.effectiveUntil && d > this.effectiveUntil) return false;
    return true;
  }

  hasBranchRole(branchId, date) {
    return Number(branchId) === Number(this.branchId) && this.isValidOn(date);
  }
}
