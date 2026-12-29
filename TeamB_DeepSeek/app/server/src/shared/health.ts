export interface HealthStatus {
  api: 'ok';
  db: 'ok' | 'down';
  redis: 'ok' | 'down';
}

export type HealthCheck = () => Promise<HealthStatus>;
