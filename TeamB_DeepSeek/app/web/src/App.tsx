import { useEffect, useState } from 'react';
import { fetchHealth, type HealthStatus } from './api.ts';
import CheckoutPage from './CheckoutPage.tsx';
import OrderPage from './OrderPage.tsx';

const LABELS: Record<string, string> = { ok: '正常', down: '異常' };

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState<'order' | 'checkout'>('order');
  // 登入（UC39）完成前，先手動輸入員工編號；種子資料的 2 號是台北信義店員工
  const [employeeId, setEmployeeId] = useState('2');

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setError('無法連線到 API'));
  }, []);

  return (
    <main style={{ fontFamily: 'sans-serif', padding: '2rem' }}>
      <style>{'@media print { body * { visibility: hidden } .printable, .printable * { visibility: visible } }'}</style>
      <h1>餐廳管理資訊系統</h1>
      {error && <p style={{ color: 'crimson' }}>{error}</p>}
      {health && (
        <p>
          API：{LABELS[health.api] ?? health.api}，資料庫：{LABELS[health.db] ?? health.db}，Redis：
          {LABELS[health.redis] ?? health.redis}
        </p>
      )}
      <p>
        <label>
          員工編號 <input value={employeeId} onChange={(e) => setEmployeeId(e.target.value.replace(/\D/g, ''))} size={6} />
        </label>
      </p>
      <nav>
        <button onClick={() => setPage('order')} disabled={page === 'order'}>
          點餐
        </button>
        <button onClick={() => setPage('checkout')} disabled={page === 'checkout'}>
          結帳
        </button>
      </nav>
      {page === 'order' ? <OrderPage key={employeeId} employeeId={employeeId} /> : <CheckoutPage key={employeeId} employeeId={employeeId} />}
    </main>
  );
}
