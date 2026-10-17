"""Real PostgreSQL workflow fixtures; all DDL/data are rolled back on exit."""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import uuid4

import psycopg2
from psycopg2 import sql

from src.services.db_utils import execute, one


@contextmanager
def isolated_database() -> Iterator[Any]:
    """Never use DATABASE_URL; require a dedicated opt-in DB with pgvector installed."""
    dsn = os.environ.get("BENCHMARK_DATABASE_URL", "").strip()
    if not dsn:
        raise ValueError("Set BENCHMARK_DATABASE_URL to a disposable PostgreSQL/pgvector DB")
    conn = psycopg2.connect(dsn, connect_timeout=5)
    try:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout='30s'")
            cur.execute("SET LOCAL lock_timeout='3s'")
            cur.execute("SELECT 1 FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace "
                        "WHERE e.extname='vector' AND n.nspname='public'")
            if cur.fetchone() is None:
                raise ValueError("Install vector in public on the TEST database first")
            schema = "bench_workflow_" + uuid4().hex
            cur.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            cur.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
            install_schema(cur)
        yield conn
    finally:
        try:
            conn.rollback()
        finally:
            conn.close()


def install_schema(cur: Any) -> None:
    """Apply existing migration content transactionally, without a commit or extension writes."""
    from scripts.migrate import MIGRATIONS, migration_sql

    cur.execute("CREATE TABLE schema_migrations(name text PRIMARY KEY, checksum text NOT NULL, "
                "applied_at timestamptz NOT NULL DEFAULT now())")
    for path in sorted(MIGRATIONS.glob("*.sql")):
        content = path.read_text(encoding="utf-8")
        statement = migration_sql(path, content, cur)
        statement = statement.replace("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;", "")
        cur.execute(statement)
        cur.execute("INSERT INTO schema_migrations(name,checksum) VALUES (%s,%s)",
                    (path.name, hashlib.sha256(content.encode()).hexdigest()))


def seed_users(conn: Any) -> dict[str, dict]:
    """Create active synthetic identities; this does not test login/token/session behavior."""
    roles = {"recruiter": "RECRUITER", "other_recruiter": "RECRUITER", "manager": "HIRING_MANAGER",
             "other_manager": "HIRING_MANAGER", "admin": "ADMIN"}
    users = {}
    for name, role in roles.items():
        identity = str(uuid4())
        execute(conn, "INSERT INTO users(id,auth_subject,role,email,full_name,account_status) "
            "VALUES (%s,%s,%s,%s,%s,'ACTIVE')", (identity, identity, role, identity + "@benchmark.invalid", name))
        users[name] = {"id": identity, "role": role, "account_status": "ACTIVE"}
    return users


def seed_application(conn: Any, context: dict, users: dict) -> str:
    """Create minimum real FK-linked records, without upload/parse/LLM/storage shortcuts claimed as E2E."""
    candidate, resume, job, application = (str(uuid4()) for _ in range(4))
    assign_actor_names(conn, context, users)
    execute(conn, "INSERT INTO candidates(id,full_name,email) VALUES (%s,%s,%s)",
            (candidate, context["case_id"], candidate + "@benchmark.invalid"))
    execute(conn, "INSERT INTO jobs(id,title,recruiter_id,hiring_manager_id,status) VALUES (%s,%s,%s,%s,'OPEN')",
            (job, context["jd_id"], users["recruiter"]["id"], users["manager"]["id"]))
    execute(conn, "INSERT INTO candidate_resumes(id,candidate_id,drive_file_id,file_name,mime_type,size_bytes,"
            "content_sha256,cv_version) VALUES (%s,%s,%s,'benchmark.docx',%s,1,%s,1)",
            (resume, candidate, resume, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "0" * 64))
    execute(conn, "INSERT INTO job_applications(id,candidate_id,resume_id,job_id,recruiter_status) "
            "VALUES (%s,%s,%s,%s,'SHORTLIST')", (application, candidate, resume, job))
    for question in context["questions"]:
        execute(conn, "INSERT INTO interview_evaluations(application_id,level,question_index,criterion,question) "
            "VALUES (%s,%s,0,%s,%s)", (application, question["level"], question["criterion"], question["question"]))
    return application


def assign_actor_names(conn: Any, context: dict, users: dict) -> None:
    """Use requested team names only on disposable test identities, not as real review signatures."""
    for role, name in context.get("actors", {}).items():
        if role not in users:
            raise ValueError("Unknown simulated workflow role")
        execute(conn, "UPDATE users SET full_name=%s WHERE id=%s", (name, users[role]["id"]))


def workflow_state(conn: Any, application: str) -> dict:
    """Snapshot workflow records, including audit history and notifications, before rollback."""
    state = one(conn, "SELECT recruiter_status,manager_decision,manager_notes,forwarded_to_manager "
                "FROM job_applications WHERE id=%s", (application,))
    for label, table in (("history", "application_status_history"), ("notifications", "manager_feedback_notifications"),
                         ("deliveries", "application_deliveries")):
        query = sql.SQL("SELECT count(*) AS count FROM {} WHERE application_id=%s").format(sql.Identifier(table))
        state[label] = one(conn, query, (application,))["count"]
    return state
