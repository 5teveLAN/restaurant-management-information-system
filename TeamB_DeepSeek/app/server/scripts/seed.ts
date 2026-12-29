import { readFile } from 'node:fs/promises';
import { createPool } from '../src/shared/db.ts';

const pool = createPool();
try {
  const sql = await readFile(new URL('./seed.sql', import.meta.url), 'utf8');
  await pool.query(sql);
  console.log('種子資料寫入完成');
} finally {
  await pool.end();
}
