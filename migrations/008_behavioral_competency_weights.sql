-- Add a dedicated, explainable weight for role-level behavioral competencies.
-- Preserve the relative ratios of existing technical/experience groups.
UPDATE jobs
SET weights = jsonb_build_object(
    'required_skills', COALESCE((weights->>'required_skills')::numeric, 0.40) * 0.85,
    'relevant_experience', COALESCE((weights->>'relevant_experience')::numeric, 0.30) * 0.85,
    'education', COALESCE((weights->>'education')::numeric, 0.15) * 0.85,
    'preferred_projects', COALESCE((weights->>'preferred_projects')::numeric, 0.15) * 0.85,
    'behavioral_competencies', 0.15
)
WHERE NOT (weights ? 'behavioral_competencies');

ALTER TABLE jobs ALTER COLUMN weights SET DEFAULT
    '{"required_skills":0.34,"relevant_experience":0.255,"education":0.1275,"preferred_projects":0.1275,"behavioral_competencies":0.15}'::jsonb;
