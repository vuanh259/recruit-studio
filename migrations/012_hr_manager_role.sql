-- Preserve checksums of applied migrations while allowing both manager roles.
ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
ALTER TABLE users ADD CONSTRAINT users_role_check
    CHECK (role IN ('ADMIN', 'HR_MANAGER', 'RECRUITER', 'HIRING_MANAGER', 'CANDIDATE'));
