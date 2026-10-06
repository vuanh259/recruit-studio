-- Keep allocated numbers even when all jobs belonging to a JD are deleted.
CREATE TABLE campaign_numbers (
    title_key text NOT NULL,
    body_hash text NOT NULL,
    number integer NOT NULL CHECK (number > 0),
    PRIMARY KEY (title_key, body_hash),
    UNIQUE (title_key, number)
);
ALTER TABLE jobs ADD COLUMN campaign_number integer CHECK (campaign_number > 0);

CREATE FUNCTION assign_campaign_number(target_job uuid, jd_body text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
    title_key_value text;
    body_hash_value text;
    allocated integer;
BEGIN
    SELECT lower(btrim(regexp_replace(title, '\s+', ' ', 'g')))
      INTO title_key_value FROM jobs WHERE id=target_job;
    IF title_key_value IS NULL OR btrim(coalesce(jd_body, '')) = '' THEN RETURN; END IF;
    body_hash_value := encode(sha256(convert_to(
        lower(btrim(regexp_replace(jd_body, '\s+', ' ', 'g'))), 'UTF8')), 'hex');
    -- Serializes allocations per title, including concurrent HR submissions.
    PERFORM pg_advisory_xact_lock(hashtextextended(current_schema() || ':campaign:' || title_key_value, 104));
    SELECT number INTO allocated FROM campaign_numbers
      WHERE title_key=title_key_value AND body_hash=body_hash_value;
    IF allocated IS NULL THEN
        SELECT coalesce(max(number), 0)+1 INTO allocated FROM campaign_numbers WHERE title_key=title_key_value;
        INSERT INTO campaign_numbers VALUES (title_key_value, body_hash_value, allocated);
    END IF;
    UPDATE jobs SET campaign_number=allocated WHERE id=target_job;
END;
$$;

DO $$
DECLARE item record;
BEGIN
    FOR item IN
        SELECT j.id,d.content FROM jobs j
        JOIN LATERAL (SELECT content FROM jds WHERE job_id=j.id ORDER BY version DESC LIMIT 1) d ON true
        ORDER BY j.created_at,j.id
    LOOP
        PERFORM assign_campaign_number(item.id,item.content);
    END LOOP;
END;
$$;

CREATE FUNCTION assign_campaign_from_jd() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM assign_campaign_number(NEW.job_id,
        (SELECT content FROM jds WHERE job_id=NEW.job_id ORDER BY version DESC LIMIT 1));
    RETURN NEW;
END;
$$;
CREATE TRIGGER jd_campaign_number AFTER INSERT ON jds
    FOR EACH ROW EXECUTE FUNCTION assign_campaign_from_jd();

CREATE FUNCTION assign_campaign_from_title() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM assign_campaign_number(NEW.id,
        (SELECT content FROM jds WHERE job_id=NEW.id ORDER BY version DESC LIMIT 1));
    RETURN NEW;
END;
$$;
CREATE TRIGGER job_campaign_number AFTER UPDATE OF title ON jobs
    FOR EACH ROW WHEN (OLD.title IS DISTINCT FROM NEW.title) EXECUTE FUNCTION assign_campaign_from_title();
