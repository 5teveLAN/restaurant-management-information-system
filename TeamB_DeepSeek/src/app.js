import express from 'express';
import { createEmployeeRouter } from './routes/employeeRoutes.js';

export function createApp({ repo, service }) {
  const app = express();
  app.use(express.json());

  app.get('/health', (req, res) => res.json({ ok: true }));

  app.use('/api/employees', createEmployeeRouter(service, repo));

  app.use((err, req, res, next) => {
    console.error(err);
    res.status(500).json({ error: '伺服器內部錯誤' });
  });

  return app;
}
