import os
from pathlib import Path
from uuid import uuid4

import psycopg2
import pytest
from psycopg2 import sql


@pytest.fixture
def campaign_db():
    dsn = os.environ.get('TEST_DATABASE_URL')
    if not dsn:
        pytest.skip('TEST_DATABASE_URL is required')
    conn = psycopg2.connect(dsn, connect_timeout=15)
    schema = 'test_campaign_' + uuid4().hex
    try:
        with conn.cursor() as cur:
            cur.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
            cur.execute(sql.SQL('SET LOCAL search_path TO {}, pg_catalog').format(sql.Identifier(schema)))
            # Exercise this migration independently of the historical 008/009
            # account migrations, which cannot both initialize a fresh schema.
            cur.execute('CREATE TABLE jobs (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), '
                        'title text NOT NULL, status text, created_at timestamptz DEFAULT now(), deleted_at timestamptz)')
            cur.execute('CREATE TABLE jds (job_id uuid REFERENCES jobs(id), version integer, content text, '
                        'UNIQUE(job_id,version))')
            cur.execute("INSERT INTO jobs(title,status) VALUES ('Existing','OPEN') RETURNING id")
            existing = cur.fetchone()[0]
            cur.execute("INSERT INTO jds VALUES (%s,1,'Original')", (existing,))
            migration = Path(__file__).resolve().parents[2] / 'migrations' / '015_persistent_campaign_numbers.sql'
            cur.execute(migration.read_text(encoding='utf-8'))
        yield conn
    finally:
        # The test schema and all records were never committed.
        conn.rollback()
        conn.close()


def create_job(conn, body, title='Junior Software'):
    with conn.cursor() as cur:
        cur.execute("INSERT INTO jobs(title,status) VALUES (%s,'OPEN') RETURNING id", (title,))
        job_id = cur.fetchone()[0]
        cur.execute("INSERT INTO jds(job_id,version,content) VALUES (%s,1,%s)", (job_id, body))
        cur.execute("SELECT campaign_number FROM jobs WHERE id=%s", (job_id,))
        return job_id, cur.fetchone()[0]


def test_numbers_survive_deleted_jobs_and_matching_jd_recreation(campaign_db):
    pg_db = campaign_db
    first, number = create_job(pg_db, 'Python')
    second, other = create_job(pg_db, 'React')
    assert (number, other) == (1, 2)
    with pg_db.cursor() as cur:
        cur.execute("UPDATE jobs SET deleted_at=now(),status='CLOSED' WHERE id=%s", (first,))
    with pg_db.cursor() as cur:
        cur.execute("SELECT campaign_number FROM jobs WHERE id=%s", (second,))
        assert cur.fetchone()[0] == 2
    _, reused = create_job(pg_db, '  PYTHON\n ')
    assert reused == 1
    _, fresh = create_job(pg_db, 'Java')
    assert fresh == 3
    with pg_db.cursor() as cur:
        cur.execute("SELECT campaign_number FROM jobs WHERE id=%s", (second,))
        assert cur.fetchone()[0] == 2


def test_jd_revisions_and_title_changes_get_the_matching_persistent_number(campaign_db):
    pg_db = campaign_db
    first, _ = create_job(pg_db, 'Python')
    _, number = create_job(pg_db, 'React')
    with pg_db.cursor() as cur:
        cur.execute("INSERT INTO jds(job_id,version,content) VALUES (%s,2,'React')", (first,))
        cur.execute("SELECT campaign_number FROM jobs WHERE id=%s", (first,))
        assert cur.fetchone()[0] == number
        cur.execute("UPDATE jobs SET title='AI Engineer' WHERE id=%s", (first,))
        cur.execute("SELECT campaign_number FROM jobs WHERE id=%s", (first,))
        assert cur.fetchone()[0] == 1


def test_existing_jobs_are_backfilled_and_keep_their_number(campaign_db):
    with campaign_db.cursor() as cur:
        cur.execute("SELECT campaign_number FROM jobs WHERE title='Existing'")
        assert cur.fetchone()[0] == 1
    _, number = create_job(campaign_db, 'Original', title='Existing')
    assert number == 1
