CREATE TABLE IF NOT EXISTS agent_instructions (
  user_id UUID PRIMARY KEY,
  instructions TEXT NOT NULL,
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE agent_instructions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "user own" ON agent_instructions
  USING (user_id = auth.uid());
