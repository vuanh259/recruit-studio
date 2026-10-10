CREATE TABLE hm_normalization_jobs (
    job_id uuid PRIMARY KEY REFERENCES jobs(id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','RUNNING','DONE','FAILED')),
    generation bigint NOT NULL DEFAULT 1,
    attempts integer NOT NULL DEFAULT 0,
    available_at timestamptz NOT NULL DEFAULT now(),
    lease_token uuid,
    lease_until timestamptz,
    last_error text,
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX hm_normalization_ready ON hm_normalization_jobs(status, available_at);
INSERT INTO hm_normalization_jobs(job_id)
SELECT DISTINCT a.job_id FROM job_applications a JOIN jobs j ON j.id=a.job_id
WHERE a.manager_decision='REJECTED' AND j.deleted_at IS NULL;
