-- Retention is independent of recommendation eligibility; no rejected CV is deleted.
ALTER TABLE candidate_resumes ADD COLUMN last_uploaded_at timestamptz;
UPDATE candidate_resumes SET last_uploaded_at = created_at;
ALTER TABLE candidate_resumes ALTER COLUMN last_uploaded_at SET DEFAULT now();
ALTER TABLE candidate_resumes ALTER COLUMN last_uploaded_at SET NOT NULL;
CREATE INDEX resumes_last_uploaded_idx ON candidate_resumes(last_uploaded_at);
CREATE INDEX rejected_applications_resume_idx ON job_applications(resume_id, job_id)
    WHERE recruiter_status = 'REJECT';

CREATE VIEW recent_rejected_cvs AS
SELECT c.id AS candidate_id, c.full_name, c.email, r.id AS resume_id,
       r.last_uploaded_at, r.processing_status, r.drive_file_id
FROM candidates c JOIN candidate_resumes r ON r.id = c.current_resume_id
WHERE r.last_uploaded_at >= ((now() AT TIME ZONE 'UTC' - interval '1 month') AT TIME ZONE 'UTC')
  AND r.last_uploaded_at <= now()
  AND EXISTS (SELECT 1 FROM job_applications a
              WHERE a.resume_id = r.id AND a.recruiter_status = 'REJECT');
