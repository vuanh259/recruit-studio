-- Restore the four-group default for new jobs. Existing custom weights and
-- immutable screening snapshots remain untouched; the application adapts legacy
-- credential weights into education when it reads them.
ALTER TABLE jobs ALTER COLUMN weights SET DEFAULT
    '{"required_skills":0.40,"relevant_experience":0.30,"education":0.15,"preferred_projects":0.15}'::jsonb;
