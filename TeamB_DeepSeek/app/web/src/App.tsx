import { useEffect, useState } from 'react';
import { fetchHealth, type HealthStatus } from './api.ts';

const LABELS: Record<string, string> = { ok: '正常', down: '異常' };

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setError('無法連線到 API'));
  }, []);

  return (
    <main style={{ fontFamily: 'sans-serif', padding: '2rem' }}>
      <h1>餐廳管理資訊系統</h1>
      <h2>系統狀態</h2>
      {error && <p style={{ color: 'crimson' }}>{error}</p>}
      {!error && !health && <p>載入中…</p>}
      {health && (
        <ul>
          <li>API：{LABELS[health.api] ?? health.api}</li>
          <li>資料庫：{LABELS[health.db] ?? health.db}</li>
          <li>Redis：{LABELS[health.redis] ?? health.redis}</li>
        </ul>
      )}
    </main>
  );
}
