-- Keep screening history for withdrawn applications while allowing a fresh
-- application for the same candidate and job when a CV is added again.
ALTER TABLE job_applications DROP CONSTRAINT IF EXISTS job_applications_candidate_id_job_id_key;
CREATE UNIQUE INDEX IF NOT EXISTS job_applications_active_candidate_job_idx
    ON job_applications(candidate_id, job_id)
    WHERE recruiter_status <> 'WITHDRAWN';
