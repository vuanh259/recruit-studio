-- Baseline for a NEW database. Existing deployments require an explicit data migration.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    auth_subject text NOT NULL UNIQUE,
    role text NOT NULL CHECK (role IN ('ADMIN', 'RECRUITER', 'CANDIDATE')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE candidates (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid UNIQUE REFERENCES users(id),
    full_name text NOT NULL CHECK (length(btrim(full_name)) > 0),
    email text NOT NULL UNIQUE CHECK (email = lower(btrim(email)) AND position('@' IN email) > 1),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    title text NOT NULL CHECK (length(btrim(title)) > 0),
    recruiter_id uuid REFERENCES users(id),
    status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'OPEN', 'CLOSED')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE jds (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id uuid NOT NULL REFERENCES jobs(id),
    version integer NOT NULL CHECK (version > 0),
    content text NOT NULL,
    drive_file_id text UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (job_id, version),
    UNIQUE (id, job_id)
);

CREATE TABLE candidate_resumes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id uuid NOT NULL REFERENCES candidates(id),
    drive_file_id text NOT NULL UNIQUE,
    file_name text NOT NULL,
    mime_type text NOT NULL CHECK (mime_type IN ('application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')),
    size_bytes bigint NOT NULL CHECK (size_bytes > 0),
    content_sha256 text NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    cv_version integer NOT NULL CHECK (cv_version > 0),
    processing_status text NOT NULL DEFAULT 'PENDING' CHECK (processing_status IN ('PENDING', 'PROCESSING', 'READY', 'FAILED', 'NEEDS_TEXT')),
    error_code text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (candidate_id, cv_version),
    UNIQUE (candidate_id, content_sha256),
    UNIQUE (id, candidate_id)
);

-- Parsing again creates a new revision, preserving the inputs of previous scores.
CREATE TABLE structured_cv (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    resume_id uuid NOT NULL REFERENCES candidate_resumes(id),
    revision integer NOT NULL CHECK (revision > 0),
    data jsonb NOT NULL CHECK (jsonb_typeof(data) = 'object'),
    extracted_text text NOT NULL,
    parser_version text NOT NULL,
    model text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (resume_id, revision),
    UNIQUE (id, resume_id)
);

CREATE TABLE structured_jd (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    jd_id uuid NOT NULL REFERENCES jds(id),
    revision integer NOT NULL CHECK (revision > 0),
    data jsonb NOT NULL CHECK (jsonb_typeof(data) = 'object'),
    parser_version text NOT NULL,
    model text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (jd_id, revision),
    UNIQUE (id, jd_id)
);

CREATE TABLE jd_criteria (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    structured_jd_id uuid NOT NULL REFERENCES structured_jd(id),
    category text NOT NULL CHECK (category IN ('SKILL', 'EXPERIENCE', 'EDUCATION', 'OTHER')),
    description text NOT NULL,
    required boolean NOT NULL DEFAULT true,
    weight numeric NOT NULL CHECK (weight >= 0 AND weight <= 1),
    UNIQUE (id, structured_jd_id)
);

CREATE TABLE job_applications (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id uuid NOT NULL REFERENCES candidates(id),
    resume_id uuid NOT NULL,
    job_id uuid NOT NULL REFERENCES jobs(id),
    recruiter_status text NOT NULL DEFAULT 'REVIEW' CHECK (recruiter_status IN ('REVIEW', 'SHORTLIST', 'REJECT', 'HIRED', 'WITHDRAWN')),
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (resume_id, candidate_id) REFERENCES candidate_resumes(id, candidate_id),
    UNIQUE (candidate_id, job_id),
    UNIQUE (id, resume_id, job_id)
);

CREATE TABLE screening_results (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id uuid NOT NULL,
    resume_id uuid NOT NULL,
    job_id uuid NOT NULL,
    jd_id uuid NOT NULL,
    structured_cv_id uuid NOT NULL,
    structured_jd_id uuid NOT NULL,
    run_key uuid NOT NULL UNIQUE,
    status text NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')),
    fit_score numeric CHECK (fit_score >= 0 AND fit_score <= 100),
    scoring_version text NOT NULL,
    scoring_config jsonb NOT NULL CHECK (jsonb_typeof(scoring_config) = 'object'),
    analyzer_model text NOT NULL,
    prompt_version text NOT NULL,
    explanation jsonb,
    interview_questions jsonb,
    error_code text,
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    FOREIGN KEY (application_id, resume_id, job_id) REFERENCES job_applications(id, resume_id, job_id),
    FOREIGN KEY (jd_id, job_id) REFERENCES jds(id, job_id),
    FOREIGN KEY (structured_cv_id, resume_id) REFERENCES structured_cv(id, resume_id),
    FOREIGN KEY (structured_jd_id, jd_id) REFERENCES structured_jd(id, jd_id),
    CHECK (status <> 'COMPLETED' OR (fit_score IS NOT NULL AND completed_at IS NOT NULL)),
    UNIQUE (id, structured_jd_id)
);

CREATE TABLE criterion_results (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    screening_result_id uuid NOT NULL,
    structured_jd_id uuid NOT NULL,
    criterion_id uuid NOT NULL,
    outcome text NOT NULL CHECK (outcome IN ('MATCHED', 'MISSING', 'PARTIAL', 'UNKNOWN')),
    score numeric NOT NULL CHECK (score >= 0 AND score <= 100),
    weight numeric NOT NULL CHECK (weight >= 0 AND weight <= 1),
    evidence jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(evidence) = 'array'),
    explanation text,
    FOREIGN KEY (screening_result_id, structured_jd_id) REFERENCES screening_results(id, structured_jd_id),
    FOREIGN KEY (criterion_id, structured_jd_id) REFERENCES jd_criteria(id, structured_jd_id),
    UNIQUE (screening_result_id, criterion_id)
);

CREATE TABLE verification_history (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    screening_result_id uuid NOT NULL REFERENCES screening_results(id),
    reviewer_id uuid NOT NULL REFERENCES users(id),
    before_value jsonb NOT NULL,
    after_value jsonb NOT NULL,
    reason text NOT NULL CHECK (length(btrim(reason)) > 0),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE application_status_history (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id uuid NOT NULL REFERENCES job_applications(id),
    actor_id uuid NOT NULL REFERENCES users(id),
    old_status text NOT NULL CHECK (old_status IN ('REVIEW', 'SHORTLIST', 'REJECT', 'HIRED', 'WITHDRAWN')),
    new_status text NOT NULL CHECK (new_status IN ('REVIEW', 'SHORTLIST', 'REJECT', 'HIRED', 'WITHDRAWN')),
    reason text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE domain_knowledge (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_uri text NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    content text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (source_uri, version)
);

-- One chunk store for CV, JD and knowledge; exactly one versioned source per chunk.
CREATE TABLE document_chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    structured_cv_id uuid REFERENCES structured_cv(id),
    structured_jd_id uuid REFERENCES structured_jd(id),
    knowledge_id uuid REFERENCES domain_knowledge(id),
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    content text NOT NULL,
    locator jsonb NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(locator) = 'object'),
    CHECK (num_nonnulls(structured_cv_id, structured_jd_id, knowledge_id) = 1),
    UNIQUE (structured_cv_id, chunk_index),
    UNIQUE (structured_jd_id, chunk_index),
    UNIQUE (knowledge_id, chunk_index)
);

CREATE TABLE embedding_models (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    name text NOT NULL,
    revision text NOT NULL,
    dimensions integer NOT NULL CHECK (dimensions > 0),
    UNIQUE (name, revision, dimensions),
    UNIQUE (id, dimensions)
);

CREATE TABLE chunk_embeddings (
    chunk_id uuid NOT NULL REFERENCES document_chunks(id),
    model_id uuid NOT NULL,
    dimensions integer NOT NULL,
    embedding vector NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (chunk_id, model_id),
    FOREIGN KEY (model_id, dimensions) REFERENCES embedding_models(id, dimensions),
    CHECK (vector_dims(embedding) = dimensions)
);

-- Persist Drive IDs BEFORE uploading so failed requests/crashes can be reconciled.
CREATE TABLE drive_uploads (
    drive_file_id text PRIMARY KEY,
    state text NOT NULL DEFAULT 'PENDING' CHECK (state IN ('PENDING', 'ATTACHED', 'CLEANED')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX jobs_recruiter_idx ON jobs(recruiter_id);
CREATE INDEX applications_job_status_idx ON job_applications(job_id, recruiter_status);
CREATE INDEX applications_resume_idx ON job_applications(resume_id, candidate_id);
CREATE INDEX screening_ranking_idx ON screening_results(job_id, jd_id, scoring_version, fit_score DESC) WHERE status = 'COMPLETED';
CREATE INDEX screening_application_idx ON screening_results(application_id, created_at DESC);
CREATE INDEX screening_cv_idx ON screening_results(structured_cv_id, resume_id);
CREATE INDEX screening_jd_idx ON screening_results(structured_jd_id, jd_id);
CREATE INDEX criterion_source_idx ON criterion_results(criterion_id, structured_jd_id);
CREATE INDEX verification_result_idx ON verification_history(screening_result_id, created_at);
CREATE INDEX status_history_application_idx ON application_status_history(application_id, created_at);
CREATE INDEX embeddings_model_idx ON chunk_embeddings(model_id);
CREATE INDEX drive_uploads_pending_idx ON drive_uploads(created_at) WHERE state = 'PENDING';

CREATE FUNCTION reject_snapshot_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Versioned input or audit record is immutable; insert a new revision';
END;
$$;

CREATE TRIGGER immutable_jds BEFORE UPDATE OR DELETE ON jds FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_cv_parse BEFORE UPDATE OR DELETE ON structured_cv FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_jd_parse BEFORE UPDATE OR DELETE ON structured_jd FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_criteria BEFORE UPDATE OR DELETE ON jd_criteria FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_verification BEFORE UPDATE OR DELETE ON verification_history FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_status_history BEFORE UPDATE OR DELETE ON application_status_history FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_knowledge BEFORE UPDATE OR DELETE ON domain_knowledge FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_chunks BEFORE UPDATE OR DELETE ON document_chunks FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();
CREATE TRIGGER immutable_embedding_models BEFORE UPDATE OR DELETE ON embedding_models FOR EACH ROW EXECUTE FUNCTION reject_snapshot_change();

CREATE FUNCTION protect_resume_source() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF ROW(NEW.id, NEW.candidate_id, NEW.drive_file_id, NEW.file_name, NEW.mime_type, NEW.size_bytes, NEW.content_sha256, NEW.cv_version)
       IS DISTINCT FROM ROW(OLD.id, OLD.candidate_id, OLD.drive_file_id, OLD.file_name, OLD.mime_type, OLD.size_bytes, OLD.content_sha256, OLD.cv_version) THEN
        RAISE EXCEPTION 'Resume source is immutable; upload a new version';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER immutable_resume_source BEFORE UPDATE ON candidate_resumes FOR EACH ROW EXECUTE FUNCTION protect_resume_source();

CREATE FUNCTION protect_application_source() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF ROW(NEW.id, NEW.candidate_id, NEW.resume_id, NEW.job_id) IS DISTINCT FROM ROW(OLD.id, OLD.candidate_id, OLD.resume_id, OLD.job_id) THEN
        RAISE EXCEPTION 'Application source is immutable';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER immutable_application_source BEFORE UPDATE ON job_applications FOR EACH ROW EXECUTE FUNCTION protect_application_source();

CREATE FUNCTION protect_screening_result() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Screening runs must be retained';
    END IF;
    IF OLD.status IN ('COMPLETED', 'FAILED') OR
       ROW(NEW.application_id, NEW.resume_id, NEW.job_id, NEW.jd_id, NEW.structured_cv_id, NEW.structured_jd_id, NEW.run_key, NEW.scoring_version, NEW.scoring_config, NEW.analyzer_model, NEW.prompt_version)
       IS DISTINCT FROM ROW(OLD.application_id, OLD.resume_id, OLD.job_id, OLD.jd_id, OLD.structured_cv_id, OLD.structured_jd_id, OLD.run_key, OLD.scoring_version, OLD.scoring_config, OLD.analyzer_model, OLD.prompt_version) THEN
        RAISE EXCEPTION 'Screening inputs and finished runs are immutable';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER immutable_screening BEFORE UPDATE OR DELETE ON screening_results FOR EACH ROW EXECUTE FUNCTION protect_screening_result();

CREATE FUNCTION protect_criterion_result() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE run_status text;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        RAISE EXCEPTION 'Criterion results are immutable';
    END IF;
    SELECT status INTO run_status FROM screening_results WHERE id = NEW.screening_result_id FOR UPDATE;
    IF run_status IN ('COMPLETED', 'FAILED') THEN
        RAISE EXCEPTION 'Finished runs cannot accept new criteria';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER immutable_criterion_result BEFORE INSERT OR UPDATE OR DELETE ON criterion_results FOR EACH ROW EXECUTE FUNCTION protect_criterion_result();
