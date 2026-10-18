-- Additive evidence context. Old records stay unverified; never backfill invented evidence.
ALTER TABLE interview_evaluations ADD COLUMN evaluation_evidence jsonb NOT NULL DEFAULT '{}'
    CHECK (jsonb_typeof(evaluation_evidence) = 'object');
ALTER TABLE job_applications ADD COLUMN manager_rationale jsonb NOT NULL DEFAULT '{}'
    CHECK (jsonb_typeof(manager_rationale) = 'object');
ALTER TABLE application_status_history ADD COLUMN decision_context jsonb NOT NULL DEFAULT '{}'
    CHECK (jsonb_typeof(decision_context) = 'object');
