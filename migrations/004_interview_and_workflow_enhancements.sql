-- Migration 004: Interview scorecard, campaign analytics support, and job workflow alignment.
-- NOTE: Resume diff / comparison is intentionally excluded per design request.

-- 1. Align jobs table with UI organization & workflow status.
ALTER TABLE jobs ADD COLUMN department text;
ALTER TABLE jobs ADD COLUMN hiring_manager text;

ALTER TABLE jobs DROP CONSTRAINT IF EXISTS jobs_status_check;
ALTER TABLE jobs ADD CONSTRAINT jobs_status_check
    CHECK (status IN ('DRAFT', 'OPEN', 'PAUSED', 'CLOSED'));

-- 2. Align job_applications recruiter status with UI pending workflow.
ALTER TABLE job_applications DROP CONSTRAINT IF EXISTS job_applications_recruiter_status_check;
ALTER TABLE job_applications ADD CONSTRAINT job_applications_recruiter_status_check
    CHECK (recruiter_status IN ('PENDING', 'REVIEW', 'SHORTLIST', 'REJECT', 'HIRED', 'WITHDRAWN'));
ALTER TABLE job_applications ALTER COLUMN recruiter_status SET DEFAULT 'PENDING';

-- 3. Enhance status history with categorized reasons for campaign analytics drill-down.
ALTER TABLE application_status_history ADD COLUMN reason_category text
    CHECK (reason_category IS NULL OR reason_category IN (
        'SKILL_GAP', 'EXPERIENCE_GAP', 'EDUCATION_GAP',
        'PRODUCTION_CLOUD', 'RAG_LLM', 'INTERVIEW_SCORE',
        'CULTURE_FIT', 'OTHER'
    ));

ALTER TABLE application_status_history DROP CONSTRAINT IF EXISTS application_status_history_old_status_check;
ALTER TABLE application_status_history ADD CONSTRAINT application_status_history_old_status_check
    CHECK (old_status IN ('PENDING', 'REVIEW', 'SHORTLIST', 'REJECT', 'HIRED', 'WITHDRAWN'));

ALTER TABLE application_status_history DROP CONSTRAINT IF EXISTS application_status_history_new_status_check;
ALTER TABLE application_status_history ADD CONSTRAINT application_status_history_new_status_check
    CHECK (new_status IN ('PENDING', 'REVIEW', 'SHORTLIST', 'REJECT', 'HIRED', 'WITHDRAWN'));

-- 4. Interview questions & 1-5 scorecard evaluation (Levels 1: Basic, 2: Applied, 3: Advanced).
CREATE TABLE interview_evaluations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id uuid NOT NULL REFERENCES job_applications(id) ON DELETE CASCADE,
    interviewer_id uuid REFERENCES users(id),
    level integer NOT NULL CHECK (level IN (1, 2, 3)),
    question_index integer NOT NULL CHECK (question_index >= 0),
    criterion text NOT NULL CHECK (length(btrim(criterion)) > 0),
    question text NOT NULL CHECK (length(btrim(question)) > 0),
    variant_version integer NOT NULL DEFAULT 0 CHECK (variant_version >= 0),
    priority text CHECK (priority IS NULL OR priority IN ('Cao', 'Trung bình', 'Thấp')),
    reason text,
    score integer CHECK (score IS NULL OR (score >= 1 AND score <= 5)),
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (application_id, level, question_index)
);

CREATE INDEX interview_evaluations_app_level_idx ON interview_evaluations(application_id, level);
CREATE INDEX interview_evaluations_interviewer_idx ON interview_evaluations(interviewer_id);

-- 5. Real-time aggregated scorecard view for Results page.
CREATE VIEW interview_scorecards AS
SELECT
    a.id AS application_id,
    a.job_id,
    a.candidate_id,
    c.full_name AS candidate_name,
    j.title AS job_title,
    count(e.id)::int AS total_questions,
    count(e.score)::int AS answered_questions,
    coalesce(sum(e.score), 0)::int AS total_score,
    round(coalesce(avg(e.score), 0)::numeric, 2) AS average_score,
    round(coalesce(avg(CASE WHEN e.level = 1 THEN e.score END), 0)::numeric, 2) AS level1_average,
    round(coalesce(avg(CASE WHEN e.level = 2 THEN e.score END), 0)::numeric, 2) AS level2_average,
    round(coalesce(avg(CASE WHEN e.level = 3 THEN e.score END), 0)::numeric, 2) AS level3_average,
    max(e.updated_at) AS last_evaluated_at
FROM job_applications a
JOIN candidates c ON c.id = a.candidate_id
JOIN jobs j ON j.id = a.job_id
LEFT JOIN interview_evaluations e ON e.application_id = a.id
GROUP BY a.id, a.job_id, a.candidate_id, c.full_name, j.title;

-- 6. Analytics Funnel view for Campaign Analytics page.
CREATE VIEW campaign_funnel_metrics AS
SELECT
    j.id AS job_id,
    j.title AS job_title,
    count(a.id)::int AS total_applications,
    count(CASE WHEN a.recruiter_status <> 'PENDING' THEN 1 END)::int AS screened_count,
    count(CASE WHEN a.recruiter_status = 'SHORTLIST' THEN 1 END)::int AS approved_count,
    count(DISTINCT CASE WHEN e.score IS NOT NULL THEN a.id END)::int AS interviewed_count,
    count(DISTINCT CASE WHEN sc.average_score >= 4.0 AND sc.answered_questions > 0 THEN a.id END)::int AS offer_ready_count
FROM jobs j
LEFT JOIN job_applications a ON a.job_id = j.id
LEFT JOIN interview_evaluations e ON e.application_id = a.id
LEFT JOIN interview_scorecards sc ON sc.application_id = a.id
GROUP BY j.id, j.title;
