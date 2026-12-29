import { can, type Operation } from '../../../shared/permissions.ts';

export type PermissionScope = 'ALL' | 'BRANCH' | 'SELF';

export interface RoleProps {
  roleId: number;
  name: string;
  permissionScope: PermissionScope;
  branchId?: number | null;
}

/** D004 Role 角色 */
export class Role {
  roleId: number;
  name: string;
  permissionScope: PermissionScope;
  /** 由 EmployeeRole 帶出的分店範圍（未指定分店的角色為 null） */
  branchId: number | null;

  constructor({ roleId, name, permissionScope, branchId = null }: RoleProps) {
    this.roleId = roleId;
    this.name = name;
    this.permissionScope = permissionScope;
    this.branchId = branchId;
  }

  checkPermission(operationType: Operation): boolean {
    return can(this, operationType);
  }

  getPermissionScope(): PermissionScope {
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
