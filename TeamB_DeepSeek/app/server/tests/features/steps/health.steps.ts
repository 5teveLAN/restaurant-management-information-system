import { Given, When, Then, After, setDefaultTimeout } from '@cucumber/cucumber';
import assert from 'node:assert/strict';
import type { Server } from 'node:http';
import { createApp } from '../../../src/app.ts';
import { createEmployeeService, createMemoryRepository } from '../../../src/modules/core/index.ts';

setDefaultTimeout(10_000);

let baseUrl = '';
let server: Server | undefined;
let response: Response;

Given('API 服務已啟動', async () => {
  const repo = createMemoryRepository();
  const service = createEmployeeService(repo);
  const app = createApp({
    repo,
    service,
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

When('我呼叫健康檢查', async () => {
  response = await fetch(`${baseUrl}/api/health`);
});

Then('回應狀態碼為 {int}', (status: number) => {
  assert.equal(response.status, status);
});

Then('回應內容為', async (expected: string) => {
  assert.deepEqual(await response.json(), JSON.parse(expected));
});
