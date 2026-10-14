"""Minimal opt-in telemetry, never accept arbitrary metadata or document content."""
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from src.services.db_utils import rows, transaction

EventName = Literal['page_view', 'active_time', 'question_copy', 'job_saved',
                    'criteria_confirmed', 'resume_uploaded', 'screening_completed',
                    'evidence_opened', 'evidence_reviewed', 'interview_generated',
                    'interview_scored', 'application_forwarded', 'manager_decided',
                    'feedback_read', 'usefulness_yes', 'usefulness_partial', 'usefulness_no']
PageName = Literal['dashboard', 'jds', 'workflow', 'candidates', 'approved',
                   'results', 'pool', 'usage', 'unknown']


class UsageEvent(BaseModel):
    model_config = ConfigDict(extra='forbid')
    event_id: UUID
    session_id: UUID
    event_name: EventName
    page_name: PageName = 'unknown'
    active_seconds: int = Field(default=0, ge=0, le=60)


def record_event(conn, user, event):
    if event.event_name != 'active_time' and event.active_seconds:
        raise HTTPException(422, 'Only active_time may include seconds')
    with transaction(conn) as cur:
        # Serialize each user's writes so concurrent requests cannot bypass the cap.
        cur.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', (user['id'],))
        cur.execute("SELECT count(*) FROM product_usage_events WHERE user_id=%s "
                    "AND created_at > now()-interval '1 minute'", (user['id'],))
        if cur.fetchone()[0] >= 60:
            raise HTTPException(429, 'Telemetry rate limit', headers={'Retry-After': '60'})
        cur.execute('INSERT INTO product_usage_events '
                    '(event_id,user_id,session_id,event_name,page_name,active_seconds) '
                    'VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (event_id) DO NOTHING',
                    (str(event.event_id), user['id'], str(event.session_id),
                     event.event_name, event.page_name, event.active_seconds))
    return {'accepted': True}


def usage_summary(conn, user, days):
    # Admin may inspect aggregate service usage; other roles see only themselves.
    scope = '' if user['role'] == 'ADMIN' else ' AND user_id=%s'
    args = (days,) if not scope else (days, user['id'])
    where = "created_at >= now() - (%s * interval '1 day')" + scope
    totals = rows(conn, 'SELECT count(*)::int AS events, '
                  'count(DISTINCT user_id)::int AS users, '
                  'count(DISTINCT session_id)::int AS sessions, '
                  'coalesce(sum(active_seconds),0)::int AS active_seconds '
                  'FROM product_usage_events WHERE ' + where, args)[0]
    counts = rows(conn, 'SELECT event_name,count(*)::int AS count '
                  'FROM product_usage_events WHERE ' + where + ' GROUP BY event_name', args)
    daily = rows(conn, "SELECT to_char(created_at AT TIME ZONE 'Asia/Ho_Chi_Minh',"
                 "'YYYY-MM-DD') AS day,count(*)::int AS events FROM product_usage_events WHERE "
                 + where + ' GROUP BY day ORDER BY day', args)
    return {'days': days, 'scope': 'all_users' if not scope else 'self',
            'totals': totals, 'event_counts': counts, 'daily': daily,
            'measurement_note': 'Opt-in client telemetry; counts are not unique candidates '
            'or a causal measure of recruiting quality. Active time excludes hidden/idle tabs.'}
