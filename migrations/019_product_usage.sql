-- Opt-in, content-free product telemetry. No document text or clipboard values.
CREATE TABLE IF NOT EXISTS product_usage_events (
    event_id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_id uuid NOT NULL,
    event_name text NOT NULL,
    page_name text NOT NULL DEFAULT 'unknown',
    active_seconds integer NOT NULL DEFAULT 0 CHECK (active_seconds BETWEEN 0 AND 60),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS product_usage_user_time ON product_usage_events(user_id, created_at);
CREATE INDEX IF NOT EXISTS product_usage_time ON product_usage_events(created_at);
