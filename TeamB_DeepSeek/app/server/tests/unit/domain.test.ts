import { test } from 'node:test';
import assert from 'node:assert/strict';

import { Employee } from '../../src/modules/core/domain/Employee.ts';
import { EmployeeRole } from '../../src/modules/core/domain/EmployeeRole.ts';
import { Role } from '../../src/modules/core/domain/Role.ts';
import { Branch } from '../../src/modules/core/domain/Branch.ts';
import { HeadOffice } from '../../src/modules/core/domain/HeadOffice.ts';

test('Employee：員工資料修改、在職狀態與在職判斷', () => {
  const employee = new Employee({
    employeeId: 1,
    branchId: 1,
    name: '王小明',
    contact: '0912-000-001',
    hiredAt: '2024-01-01',
  });

  assert.equal(employee.isEmployed('2024-01-01'), true);
  assert.equal(employee.isEmployed('2023-12-31'), false);

  employee.updateEmployeeInfo('王大明', '0912-000-999');
  assert.equal(employee.name, '王大明');
  assert.equal(employee.contact, '0912-000-999');

  employee.resign();
  assert.equal(employee.employmentStatus, 'RESIGNED');
  assert.equal(employee.isEmployed('2025-01-01'), false);

  employee.rehire();
  assert.equal(employee.employmentStatus, 'EMPLOYED');
});

test('EmployeeRole：有效期間與分店範圍判斷', () => {
  const employeeRole = new EmployeeRole({
    employeeId: 1,
    roleId: 2,
    branchId: 1,
    effectiveFrom: '2024-01-01',
    effectiveUntil: '2024-12-31',
  });

  assert.equal(employeeRole.isValidOn('2024-06-01'), true);
  assert.equal(employeeRole.isValidOn('2025-01-01'), false);
  assert.equal(employeeRole.hasBranchRole(1, '2024-06-01'), true);
  assert.equal(employeeRole.hasBranchRole(2, '2024-06-01'), false);
});

test('Role：權限檢查與權限範圍', () => {
  const manager = new Role({ roleId: 2, name: '店長', permissionScope: 'BRANCH' });
  const staff = new Role({ roleId: 3, name: '員工', permissionScope: 'SELF' });

  assert.equal(manager.checkPermission('employee:read'), true);
  assert.equal(manager.checkPermission('employee:write'), true);
  assert.equal(manager.getPermissionScope(), 'BRANCH');

  assert.equal(staff.checkPermission('employee:read'), false);
  assert.equal(staff.checkPermission('employee:write'), false);
});

test('Branch 與 HeadOffice：狀態與基本資料', () => {
  const branch = new Branch({
    branchId: 1,
    name: '台北信義店',
    address: '台北市信義區',
    phone: '02-2720-0001',
  });
  branch.closeBranch();
  assert.equal(branch.businessStatus, 'CLOSED');
  branch.openBranch();
  assert.equal(branch.businessStatus, 'OPEN');
  branch.updateBranchInfo('新地址', '02-1234-5678');
  assert.equal(branch.address, '新地址');
  assert.equal(branch.phone, '02-1234-5678');

  const headOffice = new HeadOffice({ headOfficeId: 1, name: '總部' });
  headOffice.updateHeadOfficeName('新總部');
  assert.equal(headOffice.name, '新總部');
});
