-- Authorization and Row Level Security Rules

-- Enable pgsodium and vault extensions if not already
CREATE EXTENSION IF NOT EXISTS "pgsodium";
CREATE EXTENSION IF NOT EXISTS "supabase_vault";

-- Enable RLS on LangGraph generated tables
-- Note: You MUST run the python LangGraph PostgresSaver.setup() before running this migration,
-- otherwise these tables won't exist yet!
ALTER TABLE IF EXISTS checkpoints ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS checkpoint_blobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS checkpoint_writes ENABLE ROW LEVEL SECURITY;

-- Enforce Checkpoint RLS via the thread_id
-- We assume thread_id follows the format: "<user_id>_<anything>"
CREATE POLICY "Users can only read their own checkpoints" ON checkpoints
    FOR SELECT USING (auth.uid()::text = split_part(thread_id, '_', 1));

CREATE POLICY "Users can only insert their own checkpoints" ON checkpoints
    FOR INSERT WITH CHECK (auth.uid()::text = split_part(thread_id, '_', 1));

CREATE POLICY "Users can only update their own checkpoints" ON checkpoints
    FOR UPDATE USING (auth.uid()::text = split_part(thread_id, '_', 1));

-- Enable RLS on our custom application tables
ALTER TABLE trade_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE portfolio ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view their own trade logs" ON trade_logs
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can view their own portfolio" ON portfolio
    FOR SELECT USING (auth.uid() = user_id);

-- Only a service role should be able to mutate the vault rules bypassing RLS
-- However, we shouldn't grant direct INSERT access to users directly anyway.
