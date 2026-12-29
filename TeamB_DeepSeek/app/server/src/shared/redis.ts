import { createClient } from 'redis';

export const DEFAULT_REDIS_URL = 'redis://localhost:6379';

export function createRedis(url: string = process.env.REDIS_URL ?? DEFAULT_REDIS_URL) {
  const client = createClient({ url });
  // 連線錯誤由健康檢查回報，這裡避免事件未被處理造成程式結束
  client.on('error', () => {});
  return client;
}
