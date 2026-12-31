BEGIN;

-- Shared by all Remy processes using the same OpenAI organization.
CREATE TABLE IF NOT EXISTS openai_daily_usage (
    day_utc date NOT NULL,
    tier text NOT NULL CHECK (tier IN ('senior', 'junior')),
    used_tokens bigint NOT NULL DEFAULT 0 CHECK (used_tokens >= 0),
    reserved_tokens bigint NOT NULL DEFAULT 0 CHECK (reserved_tokens >= 0),
    PRIMARY KEY (day_utc, tier)
);

-- Only the backend database owner should have access via Supabase.
ALTER TABLE openai_daily_usage ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON openai_daily_usage FROM PUBLIC;

-- Supabase can give API roles default grants, including TRUNCATE (outside RLS).
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        REVOKE ALL ON openai_daily_usage FROM anon;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        REVOKE ALL ON openai_daily_usage FROM authenticated;
    END IF;
END $$;

COMMIT;
