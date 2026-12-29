import { readFile } from 'node:fs/promises';
import { readdir } from 'node:fs/promises';
import { createPool } from '../src/shared/db.ts';

const pool = createPool();
try {
  const dir = new URL('../migrations/', import.meta.url);
  const files = (await readdir(dir)).filter((name) => name.endsWith('.sql')).sort();
  for (const file of files) {
    const sql = await readFile(new URL(file, dir), 'utf8');
    await pool.query(sql);
    console.log(`已套用 migration：${file}`);
  }
  console.log('資料表建立完成（head_office、branch、employee、role、employee_role）');
} finally {
  await pool.end();
}
