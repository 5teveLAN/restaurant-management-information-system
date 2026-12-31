import { Given, When, Then, Before, After, setDefaultTimeout } from '@cucumber/cucumber';
import assert from 'node:assert/strict';
import type { Server } from 'node:http';
import { createApp } from '../../../src/app.ts';
import {
  createEmployeeService,
  createMemoryRepository,
  type Branch,
  type Employee,
  type MemoryRepository,
  type Role,
} from '../../../src/modules/core/index.ts';

setDefaultTimeout(10_000);

let repo: MemoryRepository;
let server: Server | undefined;
let baseUrl = '';
let status = 0;
let body: any;

const branches = new Map<string, Branch>();
const employees = new Map<string, Employee>();
const roles = new Map<string, Role>();

function setupBranch(name: string): Branch {
  let branch = branches.get(name);
  if (!branch) {
    branch = repo.addBranch({ name });
    branches.set(name, branch);
  }
  return branch;
}

function ensureRole(name: string, permissionScope: 'ALL' | 'BRANCH' | 'SELF'): Role {
  let role = roles.get(name);
  if (!role) {
    role = repo.addRole({ name, permissionScope });
    roles.set(name, role);
  }
  return role;
}

function addEmployeeWithRole(name: string, branchName: string, roleName: string, scope: 'ALL' | 'BRANCH' | 'SELF') {
  const branch = setupBranch(branchName);
  const employee = repo.addEmployee({
    branchId: branch.branchId,
    name,
    contact: '0900-000-000',
    hiredAt: '2024-01-01',
  });
  repo.addEmployeeRole({
    employeeId: employee.employeeId,
    roleId: ensureRole(roleName, scope).roleId,
    branchId: branch.branchId,
    effectiveFrom: '2024-01-01',
  });
  employees.set(name, employee);
}

async function call(method: string, path: string, actorName?: string, payload?: unknown) {
  const headers: Record<string, string> = {};
  if (actorName) {
    const actor = employees.get(actorName);
    assert.ok(actor, `找不到操作者 ${actorName}`);
    headers['x-employee-id'] = String(actor.employeeId);
  }
  if (payload !== undefined) headers['content-type'] = 'application/json';
  const res = await fetch(`${baseUrl}${path}`, {
    method,
    headers,
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  status = res.status;
  body = await res.json();
}

Before(async () => {
  repo = createMemoryRepository();
  branches.clear();
  employees.clear();
  roles.clear();
  status = 0;
  body = undefined;

  const app = createApp({
    repo,
    service: createEmployeeService(repo),
    health: async () => ({ api: 'ok', db: 'ok', redis: 'ok' }),
  });
  server = app.listen(0);
  await new Promise<void>((resolve) => server!.once('listening', () => resolve()));
  const address = server.address();
  const port = typeof address === 'object' && address ? address.port : 0;
  baseUrl = `http://127.0.0.1:${port}`;
});

After(async () => {
  if (server) await new Promise<void>((resolve) => server!.close(() => resolve()));
  server = undefined;
});

// ---- 背景資料 ----
Given(/^分店「([^」]*)」已存在$/, (name: string) => {
  setupBranch(name);
});

Given(/^店長「([^」]*)」任職於「([^」]*)」$/, (name: string, branchName: string) => {
  addEmployeeWithRole(name, branchName, '店長', 'BRANCH');
});

Given(/^員工「([^」]*)」任職於「([^」]*)」$/, (name: string, branchName: string) => {
  addEmployeeWithRole(name, branchName, '員工', 'SELF');
});

Given(/^總部管理者「([^」]*)」已建立$/, (name: string) => {
  const branch = [...branches.values()][0] ?? setupBranch('總部');
  const employee = repo.addEmployee({
    branchId: branch.branchId,
    name,
    contact: '0900-000-000',
    hiredAt: '2024-01-01',
  });
  repo.addEmployeeRole({
    employeeId: employee.employeeId,
    roleId: ensureRole('總部管理者', 'ALL').roleId,
    branchId: branch.branchId,
    effectiveFrom: '2024-01-01',
  });
  employees.set(name, employee);
});

// ---- UC01 查詢員工資料 ----
When(/^「([^」]*)」查詢員工清單$/, async (actor: string) => {
  await call('GET', '/api/employees', actor);
});

When(/^未帶身分查詢員工清單$/, async () => {
  await call('GET', '/api/employees');
});

When(/^「([^」]*)」查詢員工「([^」]*)」的資料$/, async (actor: string, target: string) => {
  const targetEmployee = employees.get(target);
  assert.ok(targetEmployee, `找不到員工 ${target}`);
  await call('GET', `/api/employees/${targetEmployee.employeeId}`, actor);
});

// ---- UC02 編輯員工資料 ----
When(
  /^「([^」]*)」新增員工 姓名「([^」]*)」 聯絡方式「([^」]*)」 到職日「([^」]*)」$/,
  async (actor: string, name: string, contact: string, hiredAt: string) => {
    await call('POST', '/api/employees', actor, { name, contact, hiredAt });
  },
);

When(/^「([^」]*)」新增員工\ 姓名「([^」]*)」$/, async (actor: string, name: string) => {
  await call('POST', '/api/employees', actor, { name });
});

When(
  /^「([^」]*)」在分店「([^」]*)」新增員工 姓名「([^」]*)」 聯絡方式「([^」]*)」 到職日「([^」]*)」$/,
  async (actor: string, branchName: string, name: string, contact: string, hiredAt: string) => {
    const branch = branches.get(branchName);
    assert.ok(branch, `找不到分店 ${branchName}`);
    await call('POST', '/api/employees', actor, { branchId: branch.branchId, name, contact, hiredAt });
  },
);

When(/^「([^」]*)」修改員工「([^」]*)」的聯絡方式為「([^」]*)」$/, async (actor: string, target: string, contact: string) => {
  const targetEmployee = employees.get(target);
  assert.ok(targetEmployee, `找不到員工 ${target}`);
  await call('PATCH', `/api/employees/${targetEmployee.employeeId}`, actor, { contact });
});

When(/^「([^」]*)」修改員工「([^」]*)」的姓名為「([^」]*)」$/, async (actor: string, target: string, name: string) => {
  const targetEmployee = employees.get(target);
  assert.ok(targetEmployee, `找不到員工 ${target}`);
  await call('PATCH', `/api/employees/${targetEmployee.employeeId}`, actor, { name });
});

When(/^「([^」]*)」停用員工「([^」]*)」$/, async (actor: string, target: string) => {
  const targetEmployee = employees.get(target);
  assert.ok(targetEmployee, `找不到員工 ${target}`);
  await call('DELETE', `/api/employees/${targetEmployee.employeeId}`, actor);
});

// ---- 回應確認 ----
Then(/^回應成功$/, () => {
  assert.equal(status, 200, `預期 200，實際 ${status}：${JSON.stringify(body)}`);
});

Then(/^回應成功建立$/, () => {
  assert.equal(status, 201, `預期 201，實際 ${status}：${JSON.stringify(body)}`);
});

Then(/^回應錯誤\ (\d+)\ 且訊息為「([^」]*)」$/, (expectedStatus: number, message: string) => {
  assert.equal(status, expectedStatus, `預期 ${expectedStatus}，實際 ${status}：${JSON.stringify(body)}`);
  assert.equal(body.error, message);
});

Then(/^回應包含員工「([^」]*)」$/, (name: string) => {
  const list: Array<{ name: string }> = Array.isArray(body) ? body : [body];
  assert.ok(
    list.some((e) => e.name === name),
    `回應中找不到員工 ${name}：${JSON.stringify(body)}`,
  );
});

Then(/^回應不包含「([^」]*)」$/, (name: string) => {
  const list: Array<{ name: string }> = Array.isArray(body) ? body : [body];
  assert.ok(
    !list.some((e) => e.name === name),
    `回應不應包含 ${name}：${JSON.stringify(body)}`,
  );
});

Then(/^新員工所屬分店為「([^」]*)」$/, (branchName: string) => {
  const branch = branches.get(branchName);
  assert.ok(branch, `找不到分店 ${branchName}`);
  assert.equal(body.branchId, branch.branchId);
});

Then(/^員工「([^」]*)」的聯絡方式為「([^」]*)」$/, async (name: string, contact: string) => {
  const target = employees.get(name);
  assert.ok(target, `找不到員工 ${name}`);
  const saved = await repo.getEmployee(target.employeeId);
  assert.equal(saved?.contact, contact);
});

Then(/^員工「([^」]*)」的狀態為「([^」]*)」$/, async (name: string, employmentStatus: string) => {
  const target = employees.get(name);
  assert.ok(target, `找不到員工 ${name}`);
  const saved = await repo.getEmployee(target.employeeId);
  assert.equal(saved?.employmentStatus, employmentStatus);
});
