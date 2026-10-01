from unittest.mock import patch
from uuid import uuid4

from src.services import analytics_service


def test_hiring_manager_analytics_counts_only_delivered_applications_without_join_multiplication():
    job_id = uuid4()
    manager_id = str(uuid4())
    with (
        patch.object(analytics_service, "one", return_value={"job_title": "Backend"}) as one,
        patch.object(analytics_service, "rows", return_value=[]) as rows,
    ):
        analytics_service.get_campaign_analytics(job_id, object(), {"id": manager_id, "role": "HIRING_MANAGER"})

    funnel_sql, funnel_params = one.call_args.args[1:3]
    assert "forwarded_to_user_id=%s" in funnel_sql
    assert "count(DISTINCT a.id)" in funnel_sql
    assert funnel_params == (manager_id, str(job_id))
    reasons_sql, reasons_params = rows.call_args.args[1:3]
    assert "forwarded_to_user_id=%s" in reasons_sql
    assert reasons_params == (str(job_id), manager_id)


def test_recruiter_analytics_uses_distinct_counts_for_interview_question_joins():
    job_id = uuid4()
    with patch.object(analytics_service, "one", return_value={"job_title": "Backend"}) as one, \
            patch.object(analytics_service, "rows", return_value=[]):
        analytics_service.get_campaign_analytics(
            job_id, object(), {"id": str(uuid4()), "role": "RECRUITER"}
        )

    funnel_sql, funnel_params = one.call_args.args[1:3]
    assert "count(DISTINCT a.id)" in funnel_sql
    assert "campaign_funnel_metrics" not in funnel_sql
    assert funnel_params == (str(job_id),)
