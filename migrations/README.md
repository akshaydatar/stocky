# Database Migrations

This directory contains ordered SQL migration files for the Stocky application.
Run them sequentially in the Supabase SQL Editor in the order listed below.

---

## Migration Overview

| File | What it does |
|------|-------------|
| `001_initial_schema.sql` | Creates application tables: `trade_logs` and `portfolio`. |
| `002_auth_rls.sql` | Enables extensions, RLS on application tables, and per-user SELECT policies. |
| `003_langgraph_checkpointer.sql` | Creates the full LangGraph `PostgresSaver` schema (`checkpoint_migrations`, `checkpoints`, `checkpoint_blobs`, `checkpoint_writes`), adds `thread_id` indexes, enables RLS, and adds per-user CRUD policies. Requires Supabase Auth to be enabled first. |

---

## Run Order

```
001_initial_schema.sql
002_auth_rls.sql
003_langgraph_checkpointer.sql   ← requires Supabase Auth to be enabled first
```

---

## How to Run in the Supabase SQL Editor

1. Open your Supabase project dashboard.
2. In the left sidebar, click **SQL Editor**.
3. Click **New query**.
4. Open the migration file locally, copy its entire contents, paste into the editor.
5. Click **Run** (or press `Cmd/Ctrl + Enter`).
6. Confirm there are no errors in the output panel.
7. Repeat for the next migration file in order.

> All files are idempotent (`CREATE TABLE IF NOT EXISTS`, `INSERT … WHERE NOT EXISTS`), so re-running a migration that has already been applied is safe.

---

## Verification

### After `001_initial_schema.sql`

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('trade_logs', 'portfolio');
-- Expected: 2 rows
```

### After `002_auth_rls.sql`

```sql
-- RLS enabled
SELECT relname, relrowsecurity
FROM pg_class
WHERE relname IN ('trade_logs', 'portfolio')
  AND relnamespace = 'public'::regnamespace;

-- Policies
SELECT tablename, policyname
FROM pg_policies
WHERE tablename IN ('trade_logs', 'portfolio');
```

### After `003_langgraph_checkpointer.sql`

```sql
-- Tables
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN (
      'checkpoint_migrations', 'checkpoints',
      'checkpoint_blobs', 'checkpoint_writes'
  );
-- Expected: 4 rows

-- Migration version recorded
SELECT v FROM checkpoint_migrations;
-- Expected: 9

-- RLS enabled
SELECT relname, relrowsecurity
FROM pg_class
WHERE relname IN ('checkpoints', 'checkpoint_blobs', 'checkpoint_writes')
  AND relnamespace = 'public'::regnamespace;

-- Policies (4 per table)
SELECT tablename, policyname
FROM pg_policies
WHERE tablename IN ('checkpoints', 'checkpoint_blobs', 'checkpoint_writes')
ORDER BY tablename, policyname;

-- Indexes
SELECT indexname, tablename
FROM pg_indexes
WHERE tablename IN ('checkpoints', 'checkpoint_blobs', 'checkpoint_writes')
  AND indexname LIKE '%thread_id%';
```

---

## Notes

- **Migration 003 requires Supabase Auth to be enabled.** The RLS policies call `auth.uid()`, which Supabase Auth provides.
- **Service-role bypass**: Supabase's `service_role` Postgres role has `BYPASSRLS` by default. Backend services connecting via the service-role key can read/write all checkpoint rows without restriction — no extra policy needed.
- **thread_id convention**: Thread IDs follow the format `<auth.uid()>_<session_id>` (e.g. `550e8400-e29b-41d4-a716-446655440000_1234567890`). RLS policies match on this prefix via `LIKE`.
