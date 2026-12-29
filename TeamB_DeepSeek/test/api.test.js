import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createMemoryRepository } from '../src/repositories/memoryRepository.js';
import { createEmployeeService } from '../src/services/employeeService.js';
import { createApp } from '../src/app.js';

function setupApi(t) {
  const repo = createMemoryRepository();
  const branchA = repo.addBranch({ name: '台北信義店' });
  const branchB = repo.addBranch({ name: '台中公益店' });
  const managerRole = repo.addRole({ name: '店長', permissionScope: 'BRANCH' });
  const staffRole = repo.addRole({ name: '員工', permissionScope: 'SELF' });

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

  const service = createEmployeeService(repo);
  const app = createApp({ repo, service });
  const server = app.listen(0);
  t.after(() => server.close());
  return {
    base: new Promise((resolve) => {
      server.once('listening', () => resolve(`http://127.0.0.1:${server.address().port}`));
    }),
    managerA,
    managerB,
    staffA,
    branchA,
    branchB,
  };
}

test('API：沒有操作者身分回 401', async (t) => {
  const ctx = setupApi(t);
  const base = await ctx.base;
  const res = await fetch(`${base}/api/employees`);
  assert.equal(res.status, 401);
});

test('API：店長查詢本店員工（UC01）', async (t) => {
  const ctx = setupApi(t);
  const base = await ctx.base;
  const res = await fetch(`${base}/api/employees`, {
    headers: { 'x-employee-id': String(ctx.managerA.employeeId) },
  });
  assert.equal(res.status, 200);
  const list = await res.json();
  assert.equal(list.length, 2);
  assert.ok(list.every((e) => e.branchId === ctx.branchA.branchId));
});

test('API：店長新增與修改本店員工（UC02）', async (t) => {
  const ctx = setupApi(t);
  const base = await ctx.base;
  const headers = {
    'content-type': 'application/json',
    'x-employee-id': String(ctx.managerA.employeeId),
  };

  const createdRes = await fetch(`${base}/api/employees`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ name: '新人', contact: '0912-000-010', hiredAt: '2026-01-01' }),
  });
  assert.equal(createdRes.status, 201);
  const created = await createdRes.json();
  assert.equal(created.branchId, ctx.branchA.branchId);

  const updatedRes = await fetch(`${base}/api/employees/${created.employeeId}`, {
    method: 'PATCH',
    headers,
    body: JSON.stringify({ name: '新人改' }),
  });
  assert.equal(updatedRes.status, 200);
  assert.equal((await updatedRes.json()).name, '新人改');

  const deniedRes = await fetch(`${base}/api/employees/${ctx.managerB.employeeId}`, {
    method: 'PATCH',
    headers,
    body: JSON.stringify({ name: '竄改' }),
  });
  assert.equal(deniedRes.status, 403);
});
