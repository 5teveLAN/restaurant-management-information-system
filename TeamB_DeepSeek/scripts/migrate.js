import { readFile } from 'node:fs/promises';
import { createPool } from '../src/db/pool.js';

const pool = createPool();
try {
  const sql = await readFile(
    new URL('../db/migrations/001_shared_base.sql', import.meta.url),
    'utf8',
  );
  await pool.query(sql);
  console.log('資料表建立完成（head_office、branch、employee、role、employee_role）');
} finally {
  await pool.end();
}
