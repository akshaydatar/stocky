-- Migration 003: LangGraph Checkpointer Schema
--
-- Creates the full PostgresSaver schema that langgraph-checkpoint-postgres
-- normally scaffolds via its internal migration runner (v0 through v9).
-- Running this migration replaces the need to call `PostgresSaver.setup()`
-- from application code and makes the schema explicit, version-controlled,
-- and RLS-protected from the start.
--
-- Prerequisites:
--   - Supabase Auth must be enabled before running this migration.
--   - Migrations 001 and 002 must have already been applied.

-- ---------------------------------------------------------------------------
-- 1. Migration version tracking
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS checkpoint_migrations (
    v INTEGER PRIMARY KEY
);

-- Record that the fully-migrated schema (through internal version 9) is present.
INSERT INTO checkpoint_migrations(v)
SELECT 9
WHERE NOT EXISTS (
    SELECT 1 FROM checkpoint_migrations WHERE v = 9
);

-- ---------------------------------------------------------------------------
-- 2. Core checkpoint tables
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS checkpoints (
    thread_id             TEXT   NOT NULL,
    checkpoint_ns         TEXT   NOT NULL DEFAULT '',
    checkpoint_id         TEXT   NOT NULL,
    parent_checkpoint_id  TEXT,
    type                  TEXT,
    checkpoint            JSONB  NOT NULL,
    metadata              JSONB  NOT NULL DEFAULT '{}',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);

CREATE TABLE IF NOT EXISTS checkpoint_blobs (
    thread_id      TEXT  NOT NULL,
    checkpoint_ns  TEXT  NOT NULL DEFAULT '',
    channel        TEXT  NOT NULL,
    version        TEXT  NOT NULL,
    type           TEXT  NOT NULL,
    blob           BYTEA,
    PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
);

CREATE TABLE IF NOT EXISTS checkpoint_writes (
    thread_id      TEXT     NOT NULL,
    checkpoint_ns  TEXT     NOT NULL DEFAULT '',
    checkpoint_id  TEXT     NOT NULL,
    task_id        TEXT     NOT NULL,
    idx            INTEGER  NOT NULL,
    channel        TEXT     NOT NULL,
    type           TEXT,
    blob           BYTEA    NOT NULL,
    task_path      TEXT     NOT NULL DEFAULT '',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
);

-- ---------------------------------------------------------------------------
-- 3. Indexes on thread_id for efficient per-user lookups
--    (CONCURRENTLY omitted so these can run inside a transaction block)
-- ---------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS checkpoints_thread_id_idx
    ON checkpoints (thread_id);

CREATE INDEX IF NOT EXISTS checkpoint_blobs_thread_id_idx
    ON checkpoint_blobs (thread_id);

CREATE INDEX IF NOT EXISTS checkpoint_writes_thread_id_idx
    ON checkpoint_writes (thread_id);

-- ---------------------------------------------------------------------------
-- 4. Row Level Security
-- ---------------------------------------------------------------------------

ALTER TABLE checkpoints       ENABLE ROW LEVEL SECURITY;
ALTER TABLE checkpoint_blobs  ENABLE ROW LEVEL SECURITY;
ALTER TABLE checkpoint_writes ENABLE ROW LEVEL SECURITY;

-- ---------------------------------------------------------------------------
-- 4a. checkpoints policies
--
-- thread_id convention: "<auth.uid()>_<anything>"
-- Authenticated users may only touch rows belonging to their own UID prefix.
-- Service role has BYPASSRLS in Supabase by default — no extra policy needed.
-- ---------------------------------------------------------------------------

CREATE POLICY "checkpoints_select_own"
    ON checkpoints FOR SELECT
    USING (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoints_insert_own"
    ON checkpoints FOR INSERT
    WITH CHECK (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoints_update_own"
    ON checkpoints FOR UPDATE
    USING (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoints_delete_own"
    ON checkpoints FOR DELETE
    USING (thread_id LIKE (auth.uid()::text || '_%'));

-- ---------------------------------------------------------------------------
-- 4b. checkpoint_blobs policies
-- ---------------------------------------------------------------------------

CREATE POLICY "checkpoint_blobs_select_own"
    ON checkpoint_blobs FOR SELECT
    USING (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoint_blobs_insert_own"
    ON checkpoint_blobs FOR INSERT
    WITH CHECK (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoint_blobs_update_own"
    ON checkpoint_blobs FOR UPDATE
    USING (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoint_blobs_delete_own"
    ON checkpoint_blobs FOR DELETE
    USING (thread_id LIKE (auth.uid()::text || '_%'));

-- ---------------------------------------------------------------------------
-- 4c. checkpoint_writes policies
-- ---------------------------------------------------------------------------

CREATE POLICY "checkpoint_writes_select_own"
    ON checkpoint_writes FOR SELECT
    USING (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoint_writes_insert_own"
    ON checkpoint_writes FOR INSERT
    WITH CHECK (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoint_writes_update_own"
    ON checkpoint_writes FOR UPDATE
    USING (thread_id LIKE (auth.uid()::text || '_%'));

CREATE POLICY "checkpoint_writes_delete_own"
    ON checkpoint_writes FOR DELETE
    USING (thread_id LIKE (auth.uid()::text || '_%'));
