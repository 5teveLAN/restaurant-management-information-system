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
