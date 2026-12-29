import { can } from '../permissions.js';

/** D004 Role 角色 */
export class Role {
  constructor({ roleId, name, permissionScope, branchId = null }) {
    this.roleId = roleId;
    this.name = name;
    this.permissionScope = permissionScope;
    /** 由 EmployeeRole 帶出的分店範圍（未指定分店的角色為 null） */
    this.branchId = branchId;
  }

  checkPermission(operationType) {
    return can(this, operationType);
  }

  getPermissionScope() {
    return this.permissionScope;
  }

  toJSON() {
    return {
      roleId: this.roleId,
      name: this.name,
      permissionScope: this.permissionScope,
      branchId: this.branchId,
    };
  }
}
