CREATE TABLE job_target_profiles (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id uuid NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    version integer NOT NULL,
    status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','APPROVED','SUPERSEDED')),
    source_fingerprint text NOT NULL,
    data jsonb NOT NULL,
    created_by uuid NOT NULL REFERENCES users(id),
    reviewed_by uuid REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    reviewed_at timestamptz,
    UNIQUE(job_id, version)
);
CREATE UNIQUE INDEX job_target_profiles_approved ON job_target_profiles(job_id) WHERE status='APPROVED';
