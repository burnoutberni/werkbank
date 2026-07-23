import path from "node:path";
import Database from "better-sqlite3";

export type Db = Database.Database;

export function openDb(repoRoot: string): Db {
  const db = new Database(path.join(repoRoot, "werkbank.db"));
  db.exec(`
    CREATE TABLE IF NOT EXISTS runs (
      id TEXT PRIMARY KEY,
      task_id TEXT NOT NULL,
      status TEXT NOT NULL,
      trigger_type TEXT NOT NULL,
      idempotency_key TEXT,
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL,
      output_json TEXT
    );
    CREATE UNIQUE INDEX IF NOT EXISTS runs_task_idem_idx ON runs(task_id, idempotency_key);
    CREATE TABLE IF NOT EXISTS inbox (
      id TEXT PRIMARY KEY,
      task_id TEXT NOT NULL,
      run_id TEXT,
      type TEXT NOT NULL,
      content TEXT NOT NULL,
      resolved INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL
    );
  `);
  return db;
}
