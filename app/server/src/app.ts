import express, { type NextFunction, type Request, type Response } from 'express';
import {
  createEmployeeRouter,
  type EmployeeService,
  type Repository,
} from './modules/core/index.ts';
import type { HealthCheck } from './shared/health.ts';

export function createApp({
  repo,
  service,
  health,
}: {
  repo: Repository;
  service: EmployeeService;
  health: HealthCheck;
}) {
  const app = express();
  app.use(express.json());

  app.get('/api/health', async (req, res) => {
    res.json(await health());
  });

  app.use('/api/employees', createEmployeeRouter(service, repo));

  app.use((err: unknown, req: Request, res: Response, _next: NextFunction) => {
    console.error(err);
    res.status(500).json({ error: '伺服器內部錯誤' });
  });

  return app;
}
