from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.services.product_usage import UsageEvent, usage_summary


def test_no_arbitrary_text_or_event_names():
    valid = dict(event_id=uuid4(), session_id=uuid4(), event_name='page_view')
    UsageEvent(**valid)
    with pytest.raises(ValidationError):
        UsageEvent(**valid, cv_text='private')
    with pytest.raises(ValidationError):
        UsageEvent(**{**valid, 'event_name': 'arbitrary'})
    with pytest.raises(ValidationError):
        UsageEvent(**valid, active_seconds=61)


def test_non_admin_summary_scoped_to_self(monkeypatch):
    calls = []
    def fake_rows(conn, sql, args):
        calls.append((sql, args))
        return [{'events': 0}] if 'AS events' in sql and 'sessions' in sql else []
    monkeypatch.setattr('src.services.product_usage.rows', fake_rows)
    report = usage_summary(None, {'id': '123', 'role': 'RECRUITER'}, 30)
    assert report['scope'] == 'self'
    assert all('user_id=%s' in sql and args == (30, '123') for sql, args in calls)
