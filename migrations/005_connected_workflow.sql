ALTER TABLE jobs ADD COLUMN updated_at timestamptz NOT NULL DEFAULT now();
ALTER TABLE jobs ADD COLUMN weights jsonb NOT NULL DEFAULT
    '{"required_skills":0.4,"relevant_experience":0.3,"education":0.15,"preferred_projects":0.15}';

CREATE TABLE criterion_reviews (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    criterion_result_id uuid NOT NULL REFERENCES criterion_results(id),
    reviewer_id uuid NOT NULL REFERENCES users(id),
    review text NOT NULL CHECK (review IN ('accepted','rejected')),
    note text,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX criterion_reviews_latest_idx ON criterion_reviews(criterion_result_id, created_at DESC);
CREATE TRIGGER immutable_criterion_reviews BEFORE UPDATE OR DELETE ON criterion_reviews
    FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();

CREATE OR REPLACE VIEW campaign_funnel_metrics AS
SELECT j.id AS job_id, j.title AS job_title,
       count(a.id)::int AS total_applications,
       count(a.id) FILTER (WHERE EXISTS (SELECT 1 FROM screening_results s
           WHERE s.application_id = a.id AND s.status = 'COMPLETED'))::int AS screened_count,
       count(a.id) FILTER (WHERE a.recruiter_status IN ('SHORTLIST','HIRED'))::int AS approved_count,
       count(a.id) FILTER (WHERE sc.answered_questions > 0)::int AS interviewed_count,
       count(a.id) FILTER (WHERE sc.total_questions > 0 AND sc.answered_questions = sc.total_questions
           AND sc.average_score >= 4)::int AS offer_ready_count
FROM jobs j
LEFT JOIN job_applications a ON a.job_id = j.id
LEFT JOIN interview_scorecards sc ON sc.application_id = a.id
GROUP BY j.id, j.title;
