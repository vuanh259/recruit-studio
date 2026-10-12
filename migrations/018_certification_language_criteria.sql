-- Certifications and languages are scored as their own criteria, not as education.
ALTER TABLE jd_criteria DROP CONSTRAINT IF EXISTS jd_criteria_category_check;
ALTER TABLE jd_criteria ADD CONSTRAINT jd_criteria_category_check
    CHECK (category IN ('SKILL', 'EXPERIENCE', 'EDUCATION', 'OTHER', 'CERTIFICATION', 'LANGUAGE'));
