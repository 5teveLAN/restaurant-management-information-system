import { createApp } from './app.ts';
import { createPool } from './shared/db.ts';
import { createRedis } from './shared/redis.ts';
import type { HealthStatus } from './shared/health.ts';
import {
  createEmployeeService,
  createPgRepository,
  type Repository,
} from './modules/core/index.ts';

const pool = createPool();
const redis = createRedis();
const repo: Repository = createPgRepository(pool);
const service = createEmployeeService(repo);

redis.connect().catch((err: unknown) => {
  console.warn('Redis 連線失敗，健康檢查會顯示 down：', err instanceof Error ? err.message : err);
});

async function health(): Promise<HealthStatus> {
  let db: HealthStatus['db'] = 'down';
  let cache: HealthStatus['redis'] = 'down';

  try {
    await pool.query('SELECT 1');
    db = 'ok';
  } catch {
    db = 'down';
  }

  try {
    const pong = await Promise.race([
      redis.ping(),
      new Promise<never>((_, reject) => setTimeout(() => reject(new Error('timeout')), 1000)),
    ]);
    cache = pong === 'PONG' ? 'ok' : 'down';
  } catch {
    cache = 'down';
  }

  return { api: 'ok', db, redis: cache };
}

const app = createApp({ repo, service, health, db: pool });

const port = Number(process.env.PORT ?? 3000);
app.listen(port, () => {
  console.log(`API 已啟動：http://localhost:${port}（健康檢查 /api/health）`);
});
