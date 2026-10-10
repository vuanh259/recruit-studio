"""Bounded background normalization, persisted in existing reason JSON."""
import hashlib
import json
import logging

from psycopg2.extras import Json

from src.services.db_utils import rows

logger = logging.getLogger(__name__)


def job_skills(conn, job_id):
    snapshots = rows(conn, "SELECT s.data FROM structured_jd s JOIN jds d ON d.id=s.jd_id "
        "WHERE d.job_id=%s ORDER BY d.version DESC, "
        "(s.parser_version='hr-confirmed-v1') DESC, s.revision DESC LIMIT 1", (str(job_id),))
    data = snapshots[0].get('data', {}) if snapshots else {}
    return sorted(set(s for key in ('required_skills', 'preferred_skills') for value in data.get(key, [])
                      if (s := value if isinstance(value, str) else value.get('name', ''))))[:128]


def skills_version(skills):
    return hashlib.sha256(json.dumps(sorted(skills), ensure_ascii=False).encode()).hexdigest()


def schedule_job(job_id):
    from src.core.database import workspace_connection
    from src.services.hm_reason_queue import enqueue, wake_worker
    try:
        with workspace_connection() as conn:
            enqueue(conn, job_id)
        wake_worker()
    except Exception:
        logger.warning('HM normalization enqueue deferred; reads remain available')


def schedule_application(application_id):
    from src.core.database import workspace_connection
    try:
        with workspace_connection() as conn:
            matches = rows(conn, 'SELECT job_id FROM job_applications WHERE id=%s', (str(application_id),))
        if matches:
            schedule_job(matches[0]['job_id'])
    except Exception:
        logger.warning('HM reason normalization scheduling failed')


def normalize_job(job_id, *, heartbeat=None, lease=None):
    from src.core.database import workspace_connection
    from src.services.hm_reason_normalizer import resolve_reason_skills
    from src.services.manager_decision_insights_service import canonical_skill_name

    with workspace_connection() as conn:
        skills = job_skills(conn, job_id)
        applications = rows(conn, "SELECT id,manager_reviewed_at,manager_rejection_reasons FROM job_applications "
                            "WHERE job_id=%s AND manager_decision='REJECTED'", (str(job_id),))
    if not skills:
        return
    version = skills_version(skills)
    known = {canonical_skill_name(s) for s in skills}
    for app in applications:
        original = app['manager_rejection_reasons'] or []
        updated = []
        for reason in original:
            if heartbeat:
                heartbeat()
            item = dict(reason)
            if (item.get('category') == 'SKILL_GAP' and item.get('confirmed')
                    and item.get('evidence_source') in ('CV', 'INTERVIEW', 'HM_ASSESSMENT')
                    and (item.get('evidence_source') != 'CV' or item.get('evidence_verified'))
                    and canonical_skill_name(item.get('subject', '')) not in known
                    and item.get('_normalization_version') != version):
                item['_resolved_skills'] = resolve_reason_skills(item['subject'], skills, raise_errors=True)
                item['_normalization_version'] = version
            updated.append(item)
        if updated == original:
            continue
        if heartbeat:
            heartbeat()
        # Provider calls happen with no DB connection held. Recheck both JD and
        # feedback before saving so edits made during AI work cannot be overwritten.
        with workspace_connection() as conn:
            if skills_version(job_skills(conn, job_id)) != version:
                raise RuntimeError('JD changed during normalization')
            with conn.cursor() as cur:
                if lease:
                    # Fencing check and row lock share the same transaction as
                    # the write. A worker with an expired lease cannot save.
                    cur.execute("SELECT 1 FROM hm_normalization_jobs WHERE job_id=%s AND lease_token=%s "
                                "AND status='RUNNING' AND lease_until>now() FOR UPDATE",
                                (str(job_id), str(lease['lease_token'])))
                    if cur.fetchone() is None:
                        raise RuntimeError('Normalization lease lost')
                cur.execute("UPDATE job_applications SET manager_rejection_reasons=%s "
                            "WHERE id=%s AND manager_decision='REJECTED' AND manager_reviewed_at=%s "
                            "AND manager_rejection_reasons=%s", (Json(updated), str(app['id']),
                            app['manager_reviewed_at'], Json(original)))
                if lease and cur.rowcount != 1:
                    raise RuntimeError('HM feedback changed during normalization')
