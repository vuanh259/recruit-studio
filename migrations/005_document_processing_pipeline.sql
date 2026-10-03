-- Runtime state for the JD side of the document-processing pipeline.
ALTER TABLE jobs ADD COLUMN updated_at timestamptz NOT NULL DEFAULT now();

ALTER TABLE jds ADD COLUMN processing_status text NOT NULL DEFAULT 'PENDING'
    CHECK (processing_status IN ('PENDING', 'PROCESSING', 'READY', 'FAILED', 'NEEDS_TEXT'));
ALTER TABLE jds ADD COLUMN error_code text;

CREATE INDEX jds_processing_status_idx ON jds(processing_status, created_at);
