import pg from 'pg';

// DATE 欄位以字串（YYYY-MM-DD）回傳，避免時區造成日期偏移
pg.types.setTypeParser(1082, (value) => value);

export const DEFAULT_DATABASE_URL =
  'postgres://postgres:postgres@localhost:5432/restaurant';

export function createPool(
  databaseUrl: string = process.env.DATABASE_URL ?? DEFAULT_DATABASE_URL,
): pg.Pool {
  return new pg.Pool({ connectionString: databaseUrl });
}

export type Queryable = pg.Pool | pg.PoolClient;

/** 在同一個交易內執行，任何錯誤都整筆回復 */
export async function withTransaction<T>(pool: pg.Pool, work: (client: pg.PoolClient) => Promise<T>): Promise<T> {
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    const result = await work(client);
    await client.query('COMMIT');
    return result;
  } catch (err) {
    await client.query('ROLLBACK');
    throw err;
  } finally {
    client.release();
  }
}
