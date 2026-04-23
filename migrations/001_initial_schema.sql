-- Migrations for Stocky

-- Note: We do not explicitly create `checkpoints` tables here. 
-- The `langgraph-checkpoint-postgres` checkpointer's `setup()` method automatically scaffolds them.

-- Trade log table for auditing
CREATE TABLE IF NOT EXISTS trade_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL, -- BUY, SELL
    quantity NUMERIC NOT NULL,
    price NUMERIC NOT NULL,
    rationale TEXT,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Portfolio summary (Paper Trading)
CREATE TABLE IF NOT EXISTS portfolio (
    symbol TEXT,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    quantity NUMERIC NOT NULL DEFAULT 0,
    average_price NUMERIC NOT NULL DEFAULT 0,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, symbol)
);
