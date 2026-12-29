import express, { type Request, type Response, type Router } from 'express';
import { ServiceError, type Actor, type EmployeeService } from './service.ts';
import type { Repository } from './repository.ts';

declare module 'express-serve-static-core' {
  interface Request {
    actor?: Actor;
  }
}

function sendError(res: Response, err: unknown) {
  if (err instanceof ServiceError) {
    return res.status(err.status).json({ error: err.message });
  }
  console.error(err);
  return res.status(500).json({ error: '伺服器內部錯誤' });
}

/**
 * 員工資料路由：UC01 查詢員工資料、UC02 編輯員工資料
 * 目前以請求標頭 x-employee-id 代表操作者（正式身分驗證之後補上）
 */
export function createEmployeeRouter(service: EmployeeService, repo: Repository): Router {
  const router = express.Router();

  router.use(async (req, res, next) => {
    try {
      const employeeId = req.header('x-employee-id');
      if (!employeeId) {
        return res.status(401).json({ error: '缺少操作者身分（x-employee-id）' });
      }
      const employee = await repo.getEmployee(Number(employeeId));
      if (!employee) {
        return res.status(401).json({ error: '查無操作者員工資料' });
      }
      req.actor = {
        employeeId: employee.employeeId,
        branchId: employee.branchId,
        roles: await repo.listEmployeeRoles(employee.employeeId),
      };
      next();
    } catch (err) {
      next(err);
    }
  });

  // UC01 查詢員工資料
  router.get('/', async (req: Request, res: Response) => {
    try {
      const rawBranchId = req.query.branchId;
      const branchId = typeof rawBranchId === 'string' ? Number(rawBranchId) : undefined;
      const employees = await service.listEmployees(req.actor!, { branchId });
      res.json(employees.map((e) => e.toJSON()));
    } catch (err) {
      sendError(res, err);
    }
  });

  router.get('/:id', async (req: Request, res: Response) => {
    try {
      const employee = await service.getEmployee(req.actor!, Number(req.params.id));
      res.json(employee.toJSON());
    } catch (err) {
      sendError(res, err);
    }
  });

  // UC02 編輯員工資料
  router.post('/', async (req: Request, res: Response) => {
    try {
      const employee = await service.createEmployee(req.actor!, req.body ?? {});
      res.status(201).json(employee.toJSON());
    } catch (err) {
      sendError(res, err);
    }
  });

  router.patch('/:id', async (req: Request, res: Response) => {
    try {
      const employee = await service.updateEmployee(req.actor!, Number(req.params.id), req.body ?? {});
      res.json(employee.toJSON());
    } catch (err) {
      sendError(res, err);
    }
  });

  // 停用（離職）員工資料
  router.delete('/:id', async (req: Request, res: Response) => {
    try {
      const employee = await service.deactivateEmployee(req.actor!, Number(req.params.id));
      res.json(employee.toJSON());
    } catch (err) {
      sendError(res, err);
    }
  });

  return router;
}
