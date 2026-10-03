-- Repair display names using the latest parse of each candidate's current CV.
-- Records without an extracted name need to be parsed again.
UPDATE candidates c
SET full_name = parsed.full_name
FROM candidate_resumes r
CROSS JOIN LATERAL (
    SELECT NULLIF(BTRIM(s.data #>> '{personal_info,full_name}'), '') AS full_name
    FROM structured_cv s
    WHERE s.resume_id = r.id
    ORDER BY s.revision DESC
    LIMIT 1
) parsed
WHERE c.current_resume_id = r.id
  AND c.id = r.candidate_id
  AND parsed.full_name IS NOT NULL
  AND c.full_name IS DISTINCT FROM parsed.full_name;
