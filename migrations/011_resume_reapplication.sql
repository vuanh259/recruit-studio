-- 002's unconditional uniqueness prevents reattaching a withdrawn CV.
-- 010 already enforces one active application per candidate/job; keep that
-- partial index and preserve all withdrawn applications and screening history.
ALTER TABLE job_applications
    DROP CONSTRAINT IF EXISTS application_candidate_job_resume_key;
