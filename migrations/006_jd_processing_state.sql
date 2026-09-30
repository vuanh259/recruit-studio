-- JD content is immutable, but its processing state is maintained by the pipeline.
CREATE FUNCTION protect_jd_snapshot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Versioned input or audit record is immutable; insert a new revision';
    END IF;

    IF ROW(NEW.id, NEW.job_id, NEW.version, NEW.content, NEW.drive_file_id, NEW.created_at)
       IS DISTINCT FROM ROW(OLD.id, OLD.job_id, OLD.version, OLD.content, OLD.drive_file_id, OLD.created_at) THEN
        RAISE EXCEPTION 'Versioned input or audit record is immutable; insert a new revision';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER immutable_jds ON jds;
CREATE TRIGGER immutable_jds BEFORE UPDATE OR DELETE ON jds
    FOR EACH ROW EXECUTE FUNCTION protect_jd_snapshot();
