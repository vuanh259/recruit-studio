-- Explicit HM feedback; legacy notes remain notes, never inferred reasons.
ALTER TABLE job_applications ADD COLUMN manager_rejection_reasons jsonb NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(manager_rejection_reasons) = 'array');
