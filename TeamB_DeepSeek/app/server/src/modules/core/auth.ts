import type { NextFunction, Request, Response } from 'express';
import type { Repository } from './repository.ts';
import type { Actor } from './service.ts';

declare module 'express-serve-static-core' {
  interface Request {
    actor?: Actor;
  }
}

/**
 * 目前以請求標頭 x-employee-id 代表操作者。
 * 這不是身分驗證，任何人都能冒用；UC39 登入完成後要換掉。
 */
export function authenticate(repo: Repository) {
  return async (req: Request, res: Response, next: NextFunction) => {
    try {
      const employeeId = req.header('x-employee-id');
      if (!employeeId || !/^\d+$/.test(employeeId)) {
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
  };
}
