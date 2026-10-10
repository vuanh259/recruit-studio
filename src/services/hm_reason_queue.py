"""Postgres outbox with expiring, fenced leases; safe across app workers."""
import logging
from threading import Event, Thread
from uuid import uuid4

from src.services.db_utils import rows

logger = logging.getLogger(__name__)
_stop = Event()
_wake = Event()
_thread = None


def enqueue(conn, job_id, *, changed=False):
    with conn.cursor() as cur:
        cur.execute("""INSERT INTO hm_normalization_jobs(job_id) VALUES (%s)
            ON CONFLICT(job_id) DO UPDATE SET
              generation=hm_normalization_jobs.generation + CASE WHEN %s THEN 1 ELSE 0 END,
              status=CASE WHEN hm_normalization_jobs.status='RUNNING' THEN 'RUNNING'
                          WHEN %s OR hm_normalization_jobs.status='DONE' THEN 'PENDING'
                          ELSE hm_normalization_jobs.status END,
              attempts=CASE WHEN %s THEN 0
                            ELSE hm_normalization_jobs.attempts END,
              available_at=CASE WHEN %s THEN now() ELSE hm_normalization_jobs.available_at END,
              updated_at=now()""", (str(job_id), changed, changed, changed, changed))


def claim():
    from src.core.database import workspace_connection
    token = str(uuid4())
    with workspace_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE hm_normalization_jobs SET status='FAILED',lease_token=NULL,lease_until=NULL, "
                        "last_error='LeaseExpired',updated_at=now() WHERE status='RUNNING' "
                        "AND lease_until<now() AND attempts>=5")
        found = rows(conn, """WITH picked AS (
            SELECT job_id FROM hm_normalization_jobs
            WHERE attempts<5 AND ((status='PENDING' AND available_at<=now())
                OR (status='RUNNING' AND lease_until<now()))
            ORDER BY available_at FOR UPDATE SKIP LOCKED LIMIT 1)
            UPDATE hm_normalization_jobs q SET status='RUNNING',attempts=attempts+1,
                lease_token=%s,lease_until=now()+interval '90 seconds',updated_at=now()
            FROM picked WHERE q.job_id=picked.job_id
            RETURNING q.job_id,q.generation,q.attempts,q.lease_token""", (token,))
    return found[0] if found else None


def renew(job):
    from src.core.database import workspace_connection
    if _stop.is_set():
        raise RuntimeError('Worker stopping')
    with workspace_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE hm_normalization_jobs SET lease_until=now()+interval '90 seconds' "
                        "WHERE job_id=%s AND lease_token=%s AND status='RUNNING' AND lease_until>now()",
                        (str(job['job_id']), str(job['lease_token'])))
            if cur.rowcount != 1:
                raise RuntimeError('Normalization lease lost')


def finish(job, error=None):
    from src.core.database import workspace_connection
    with workspace_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""UPDATE hm_normalization_jobs SET
                status=CASE WHEN generation<>%s THEN 'PENDING'
                     WHEN %s THEN CASE WHEN attempts>=5 THEN 'FAILED' ELSE 'PENDING' END ELSE 'DONE' END,
                attempts=CASE WHEN generation<>%s THEN 0 ELSE attempts END,
                available_at=now()+make_interval(secs => CASE WHEN generation<>%s THEN 0
                    WHEN %s THEN LEAST(900,30*power(2,LEAST(attempts,5))::integer) ELSE 0 END),
                lease_token=NULL,lease_until=NULL,last_error=%s,updated_at=now()
                WHERE job_id=%s AND lease_token=%s AND status='RUNNING'""",
                (job['generation'], error is not None, job['generation'], job['generation'], error is not None,
                 type(error).__name__ if error else None, str(job['job_id']), str(job['lease_token'])))


def process_one():
    job = claim()
    if job is None:
        return False
    error = None
    try:
        from src.services.hm_reason_background import normalize_job
        normalize_job(job['job_id'], heartbeat=lambda: renew(job), lease=job)
    except Exception as exc:
        error = exc
        logger.warning('HM normalization deferred (%s)', type(exc).__name__)
    finish(job, error)
    return True


def _run():
    while not _stop.is_set():
        try:
            if process_one():
                continue
        except Exception as exc:
            logger.warning('HM queue temporarily unavailable (%s)', type(exc).__name__)
        _wake.wait(10)
        _wake.clear()


def start_worker():
    global _thread
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()
    _thread = Thread(target=_run, name='hm-normalization', daemon=True)
    _thread.start()


def wake_worker():
    _wake.set()


def stop_worker():
    _stop.set()
    _wake.set()
    if _thread is not None:
        _thread.join(timeout=2)
