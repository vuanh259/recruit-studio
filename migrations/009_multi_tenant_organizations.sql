-- 009_multi_tenant_organizations.sql: Multi-tenant SaaS support with Organizations & Role-Based Access for HR and Hiring Managers.

-- 1. Create organizations table
CREATE TABLE IF NOT EXISTS organizations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL CHECK (length(btrim(name)) > 0),
    slug text NOT NULL UNIQUE CHECK (length(btrim(slug)) > 0),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- 2. Update users role check constraint to include HIRING_MANAGER
ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
ALTER TABLE users ADD CONSTRAINT users_role_check CHECK (role IN ('ADMIN', 'HR_MANAGER', 'RECRUITER', 'HIRING_MANAGER', 'CANDIDATE'));

-- 3. Add org_id to users
ALTER TABLE users ADD COLUMN IF NOT EXISTS org_id uuid REFERENCES organizations(id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS idx_users_org_id ON users(org_id);

-- 4. Add org_id and hiring_manager_id to jobs
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS org_id uuid REFERENCES organizations(id) ON DELETE CASCADE;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS hiring_manager_id uuid REFERENCES users(id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS idx_jobs_org_id ON jobs(org_id);
CREATE INDEX IF NOT EXISTS idx_jobs_hiring_manager_id ON jobs(hiring_manager_id);

-- 5. Add org_id and manager forwarding/decision fields to job_applications
ALTER TABLE job_applications ADD COLUMN IF NOT EXISTS org_id uuid REFERENCES organizations(id) ON DELETE CASCADE;
ALTER TABLE job_applications ADD COLUMN IF NOT EXISTS forwarded_to_manager boolean NOT NULL DEFAULT false;
ALTER TABLE job_applications ADD COLUMN IF NOT EXISTS manager_decision text NOT NULL DEFAULT 'PENDING' CHECK (manager_decision IN ('PENDING', 'ACCEPTED', 'REJECTED'));
ALTER TABLE job_applications ADD COLUMN IF NOT EXISTS manager_notes text;
ALTER TABLE job_applications ADD COLUMN IF NOT EXISTS manager_reviewed_at timestamptz;
CREATE INDEX IF NOT EXISTS idx_job_applications_org_id ON job_applications(org_id);
CREATE INDEX IF NOT EXISTS idx_job_applications_forwarded ON job_applications(forwarded_to_manager);

-- 6. Add org_id to candidates
ALTER TABLE candidates ADD COLUMN IF NOT EXISTS org_id uuid REFERENCES organizations(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS idx_candidates_org_id ON candidates(org_id);

-- 7. Provision default organization and backfill existing data for 100% backward compatibility
INSERT INTO organizations (id, name, slug)
VALUES ('00000000-0000-0000-0000-000000000001', 'Default Workspace', 'default')
ON CONFLICT (slug) DO NOTHING;

UPDATE users SET org_id = '00000000-0000-0000-0000-000000000001' WHERE org_id IS NULL;
UPDATE jobs SET org_id = '00000000-0000-0000-0000-000000000001' WHERE org_id IS NULL;
UPDATE candidates SET org_id = '00000000-0000-0000-0000-000000000001' WHERE org_id IS NULL;
UPDATE job_applications SET org_id = '00000000-0000-0000-0000-000000000001' WHERE org_id IS NULL;
