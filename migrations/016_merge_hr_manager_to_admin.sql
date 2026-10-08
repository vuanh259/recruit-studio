-- Migrate existing HR_MANAGER users to ADMIN and update users_role_check constraint
UPDATE users SET role = 'ADMIN' WHERE role = 'HR_MANAGER';

ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
ALTER TABLE users ADD CONSTRAINT users_role_check
    CHECK (role IN ('ADMIN', 'RECRUITER', 'HIRING_MANAGER', 'CANDIDATE'));
