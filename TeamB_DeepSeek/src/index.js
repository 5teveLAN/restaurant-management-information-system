import { createApp } from './app.js';
import { createPool } from './db/pool.js';
import { createPgRepository } from './repositories/pgRepository.js';
import { createEmployeeService } from './services/employeeService.js';

const pool = createPool();
const repo = createPgRepository(pool);
const service = createEmployeeService(repo);
const app = createApp({ repo, service });

const port = Number(process.env.PORT ?? 3000);
app.listen(port, () => {
  console.log(`共用基礎 API 已啟動：http://localhost:${port}`);
});
