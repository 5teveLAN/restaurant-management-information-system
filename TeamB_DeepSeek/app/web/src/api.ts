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
