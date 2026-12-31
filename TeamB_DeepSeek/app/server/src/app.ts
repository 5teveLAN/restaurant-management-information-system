import express, { type NextFunction, type Request, type Response } from 'express';
import {
  createEmployeeRouter,
  type EmployeeService,
  type Repository,
} from './modules/core/index.ts';
import { createOrderRouter, createOrderService, type Printer } from './modules/order/index.ts';
import type { HealthCheck } from './shared/health.ts';
import type { Pool } from 'pg';

/** 模擬印表機：輸出到伺服器主控台 */
const consolePrinter: Printer = async (slip) => console.log(slip);

export function createApp({
  repo,
  service,
  health,
  db,
  printer = consolePrinter,
}: {
  repo: Repository;
  service: EmployeeService;
  health: HealthCheck;
  /** 有給資料庫才掛上點餐結帳 API */
  db?: Pool;
  printer?: Printer;
}) {
  const app = express();
  app.use(express.json());

  app.get('/api/health', async (req, res) => {
    res.json(await health());
  });

  app.use('/api/employees', createEmployeeRouter(service, repo));
  if (db) app.use('/api', createOrderRouter(createOrderService(db, printer), repo));

  app.use((err: unknown, req: Request, res: Response, _next: NextFunction) => {
    console.error(err);
    res.status(500).json({ error: '伺服器內部錯誤' });
  });

  return app;
}
