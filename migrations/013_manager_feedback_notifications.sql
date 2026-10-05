-- Notifications are created only for decisions made after this migration.
CREATE TABLE manager_feedback_notifications (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id uuid NOT NULL REFERENCES job_applications(id),
    reviewed_at timestamptz NOT NULL,
    recipient_id uuid NOT NULL REFERENCES users(id),
    actor_id uuid NOT NULL REFERENCES users(id),
    read_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (application_id, reviewed_at, recipient_id)
);
CREATE INDEX manager_feedback_recipient_unread_idx
    ON manager_feedback_notifications(recipient_id, created_at DESC)
    WHERE read_at IS NULL;
