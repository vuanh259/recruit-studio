-- Keep immutable screening evidence while removing deleted campaigns from the UI.
ALTER TABLE jobs ADD COLUMN deleted_at timestamptz;
