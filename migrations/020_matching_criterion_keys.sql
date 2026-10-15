-- Stable aggregate criterion identities; legacy and human-authored rows remain untouched.
ALTER TABLE jd_criteria ADD COLUMN criterion_key text;
ALTER TABLE jd_criteria ADD CONSTRAINT uq_jd_criteria_snapshot_key
    UNIQUE (structured_jd_id, criterion_key);

-- Short transaction claim. No advisory/session lock dependency on pooler mode.
CREATE TABLE screening_run_leases (
    run_key uuid PRIMARY KEY,
    application_id uuid NOT NULL REFERENCES job_applications(id) ON DELETE CASCADE,
    owner uuid NOT NULL,
    expires_at timestamptz NOT NULL
);
CREATE INDEX idx_screening_run_leases_expiry ON screening_run_leases(expires_at);
