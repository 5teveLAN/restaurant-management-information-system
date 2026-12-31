import express, { type Request, type Response, type Router } from 'express';
import { authenticate, ServiceError, type Repository } from '../core/index.ts';
import type { OrderService } from './service.ts';

export function createOrderRouter(service: OrderService, repo: Repository): Router {
  const router = express.Router();
  const auth = authenticate(repo);

  function handle(work: (req: Request) => Promise<unknown>, status = 200) {
    return async (req: Request, res: Response) => {
      try {
        res.status(status).json(await work(req));
      } catch (err) {
        if (err instanceof ServiceError) return void res.status(err.status).json({ error: err.message });
        console.error(err);
        res.status(500).json({ error: '伺服器內部錯誤' });
      }
    };
  }

  router.get('/tables', auth, handle((req) => service.listTables(req.actor!)));
  router.get(
    '/tables/:tableNumber/menu',
    auth,
    handle((req) => service.menuForTable(req.actor!, String(req.params.tableNumber))),
  );
  router.post('/orders', auth, handle((req) => service.createOrder(req.actor!, req.body ?? {}), 201));
  router.post(
    '/orders/:orderId/checkout',
    auth,
    handle((req) => service.startCheckout(req.actor!, String(req.params.orderId))),
  );
  router.post(
    '/checkouts/:checkoutId/payment',
    auth,
    handle((req) => service.pay(req.actor!, String(req.params.checkoutId), req.body ?? {})),
  );

  return router;
}
