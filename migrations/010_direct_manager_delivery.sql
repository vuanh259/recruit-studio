-- Role is an account work mode; deliveries belong to immutable user IDs.
ALTER TABLE job_applications ADD COLUMN forwarded_to_user_id uuid REFERENCES users(id);
ALTER TABLE job_applications ADD COLUMN forwarded_by_user_id uuid REFERENCES users(id);
ALTER TABLE job_applications ADD COLUMN forwarded_at timestamptz;
CREATE INDEX application_recipient_idx ON job_applications(forwarded_to_user_id, forwarded_at DESC);
-- Only backfill explicit assignments. Unassigned historical forwards remain HR-only.
UPDATE job_applications a SET forwarded_to_user_id=j.hiring_manager_id,
    forwarded_by_user_id=j.recruiter_id, forwarded_at=a.created_at
FROM jobs j WHERE j.id=a.job_id AND a.forwarded_to_manager=true AND j.hiring_manager_id IS NOT NULL;
CREATE TABLE application_deliveries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id uuid NOT NULL REFERENCES job_applications(id),
    sender_id uuid NOT NULL REFERENCES users(id),
    recipient_id uuid NOT NULL REFERENCES users(id),
    notes text,
    sent_at timestamptz NOT NULL DEFAULT now()
);
