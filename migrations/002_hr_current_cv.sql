-- HR manages a single current CV in the library; historical screening inputs remain immutable.
ALTER TABLE candidates ADD COLUMN current_resume_id uuid;
ALTER TABLE candidates ADD CONSTRAINT candidates_current_resume_owner_fk
    FOREIGN KEY (current_resume_id, id) REFERENCES candidate_resumes(id, candidate_id);

UPDATE candidates c SET current_resume_id = (
    SELECT r.id FROM candidate_resumes r WHERE r.candidate_id = c.id
    ORDER BY r.cv_version DESC LIMIT 1
);

-- Reapplication with changed content is a new submission, not an edit of an old score's input.
ALTER TABLE job_applications DROP CONSTRAINT job_applications_candidate_id_job_id_key;
ALTER TABLE job_applications ADD CONSTRAINT application_candidate_job_resume_key
    UNIQUE (candidate_id, job_id, resume_id);

CREATE VIEW candidate_library AS
SELECT c.id AS candidate_id, c.full_name, c.email,
       r.id AS resume_id, r.drive_file_id, r.file_name, r.mime_type,
       r.cv_version, r.processing_status, r.created_at AS resume_created_at
FROM candidates c
JOIN candidate_resumes r ON r.id = c.current_resume_id;
