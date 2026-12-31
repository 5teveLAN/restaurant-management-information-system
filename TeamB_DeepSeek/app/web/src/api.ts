export interface HealthStatus {
  api: 'ok';
  db: 'ok' | 'down';
  redis: 'ok' | 'down';
}

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch('/api/health');
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export interface Table {
  tableNumber: string;
  status: string;
}

export interface MenuItem {
  menuItemId: string;
  name: string;
  price: string;
}

export interface Order {
  orderId: string;
  status: string;
  tableNumber: string;
  lines: { name: string; quantity: number; note: string; amount: string }[];
  total: string;
}

async function request<T>(employeeId: string, method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method,
    headers: { 'content-type': 'application/json', 'x-employee-id': employeeId },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(data?.error ?? `HTTP ${res.status}`);
  return data as T;
}

export const fetchTables = (employeeId: string) => request<Table[]>(employeeId, 'GET', '/tables');

export const fetchMenu = (employeeId: string, tableNumber: string) =>
  request<MenuItem[]>(employeeId, 'GET', `/tables/${encodeURIComponent(tableNumber)}/menu`);

export const createOrder = (
  employeeId: string,
  tableNumber: string,
  lines: { menuItemId: string; quantity: number; note: string }[],
) =>
  request<{ order: Order; slip: string; printed: boolean }>(employeeId, 'POST', '/orders', { tableNumber, lines });

export const startCheckout = (employeeId: string, orderId: string) =>
  request<{ checkoutId: string; order: Order; amountDue: string }>(
    employeeId,
    'POST',
    `/orders/${encodeURIComponent(orderId)}/checkout`,
  );

export const payCash = (employeeId: string, checkoutId: string, amountReceived: string) =>
  request<{ change: string; receipt: { receiptNo: string; text: string } }>(
    employeeId,
    'POST',
    `/checkouts/${checkoutId}/payment`,
    { method: 'CASH', amountReceived },
  );
