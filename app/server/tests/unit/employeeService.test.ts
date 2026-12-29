import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createMemoryRepository } from '../../src/modules/core/index.ts';
import {
  createEmployeeService,
  ServiceError,
  type Actor,
} from '../../src/modules/core/index.ts';
import type { Employee } from '../../src/modules/core/domain/Employee.ts';

function setup() {
  const repo = createMemoryRepository();
  const service = createEmployeeService(repo);

  const branchA = repo.addBranch({ name: '台北信義店' });
  const branchB = repo.addBranch({ name: '台中公益店' });

  const managerRole = repo.addRole({ name: '店長', permissionScope: 'BRANCH' });
  const staffRole = repo.addRole({ name: '員工', permissionScope: 'SELF' });
  const hqRole = repo.addRole({ name: '總部管理者', permissionScope: 'ALL' });

  const managerA = repo.addEmployee({
    branchId: branchA.branchId,
    name: '王小明',
    contact: '0912-000-001',
    hiredAt: '2024-01-01',
  });
  repo.addEmployeeRole({
    employeeId: managerA.employeeId,
    roleId: managerRole.roleId,
    branchId: branchA.branchId,
    effectiveFrom: '2024-01-01',
  });

  const staffA = repo.addEmployee({
    branchId: branchA.branchId,
    name: '陳小華',
    contact: '0912-000-002',
    hiredAt: '2025-06-01',
  });
  repo.addEmployeeRole({
    employeeId: staffA.employeeId,
    roleId: staffRole.roleId,
    branchId: branchA.branchId,
    effectiveFrom: '2025-06-01',
  });

  const managerB = repo.addEmployee({
    branchId: branchB.branchId,
    name: '林小美',
    contact: '0912-000-003',
    hiredAt: '2024-03-01',
  });
  repo.addEmployeeRole({
    employeeId: managerB.employeeId,
    roleId: managerRole.roleId,
    branchId: branchB.branchId,
    effectiveFrom: '2024-03-01',
  });

  const hq = repo.addEmployee({
    branchId: branchA.branchId,
    name: '總部人員',
    contact: '0912-000-009',
    hiredAt: '2024-01-01',
  });
  repo.addEmployeeRole({
    employeeId: hq.employeeId,
    roleId: hqRole.roleId,
    branchId: branchA.branchId,
    effectiveFrom: '2024-01-01',
  });

  async function actorOf(employee: Employee): Promise<Actor> {
    return {
      employeeId: employee.employeeId,
      branchId: employee.branchId,
      roles: await repo.listEmployeeRoles(employee.employeeId),
    };
  }

  return { repo, service, branchA, branchB, managerA, managerB, staffA, hq, actorOf };
}

test('UC01 店長只能查到本店員工', async () => {
  const { service, managerA, actorOf } = setup();
  const actor = await actorOf(managerA);

  const list = await service.listEmployees(actor);
  assert.equal(list.length, 3); // 王小明、陳小華、總部人員（都屬台北店）
  assert.ok(list.every((e) => e.branchId === managerA.branchId));
});

test('UC01 店長查他店員工會被擋下', async () => {
  const { service, managerA, branchB, actorOf } = setup();
  const actor = await actorOf(managerA);

  await assert.rejects(
    () => service.listEmployees(actor, { branchId: branchB.branchId }),
    (err) => err instanceof ServiceError && err.status === 403,
  );

  const other = await service.listEmployees(actor);
  await assert.rejects(
    () => service.getEmployee(actor, other.length + 99),
    (err) => err instanceof ServiceError && err.status === 404,
  );
});

test('UC01 員工沒有查詢員工資料的權限', async () => {
  const { service, staffA, actorOf } = setup();
  const actor = await actorOf(staffA);

  await assert.rejects(
    () => service.listEmployees(actor),
    (err) => err instanceof ServiceError && err.status === 403,
  );
});

test('UC01 總部管理者可查詢全部員工', async () => {
  const { service, hq, actorOf } = setup();
  const actor = await actorOf(hq);

  const list = await service.listEmployees(actor);
  assert.equal(list.length, 4);
});

test('UC02 店長新增員工（未指定分店時自動歸本店）', async () => {
  const { service, managerA, actorOf } = setup();
  const actor = await actorOf(managerA);

  const created = await service.createEmployee(actor, {
    name: '新人',
    contact: '0912-000-010',
    hiredAt: '2026-01-01',
  });
  assert.equal(created.branchId, managerA.branchId);
  assert.equal(created.employmentStatus, 'EMPLOYED');
});

test('UC02 店長不能新增或編輯他店員工', async () => {
  const { service, managerA, managerB, branchB, actorOf } = setup();
  const actor = await actorOf(managerA);

  await assert.rejects(
    () =>
      service.createEmployee(actor, {
        name: '新人',
        contact: '0912-000-011',
        hiredAt: '2026-01-01',
        branchId: branchB.branchId,
      }),
    (err) => err instanceof ServiceError && err.status === 403,
  );

  await assert.rejects(
    () => service.updateEmployee(actor, managerB.employeeId, { name: '竄改' }),
    (err) => err instanceof ServiceError && err.status === 403,
  );
});

test('UC02 店長可修改本店員工資料，並可停用', async () => {
  const { service, managerA, staffA, actorOf } = setup();
  const actor = await actorOf(managerA);

  const updated = await service.updateEmployee(actor, staffA.employeeId, {
    name: '陳小花',
    contact: '0912-000-099',
  });
  assert.equal(updated.name, '陳小花');
  assert.equal(updated.contact, '0912-000-099');

  const resigned = await service.deactivateEmployee(actor, staffA.employeeId);
  assert.equal(resigned.employmentStatus, 'RESIGNED');
});

test('UC02 缺少必填欄位回 400', async () => {
  const { service, managerA, actorOf } = setup();
  const actor = await actorOf(managerA);

  await assert.rejects(
    () => service.createEmployee(actor, { name: '只有名字' }),
    (err) => err instanceof ServiceError && err.status === 400,
  );
});
