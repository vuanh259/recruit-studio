from contextlib import contextmanager
from unittest.mock import Mock

from src.services import hm_reason_background as background
from src.services import manager_decision_insights_service as insights


def test_read_uses_saved_normalization_without_calling_ai(monkeypatch):
    skills = ['NLP', 'Python']
    version = background.skills_version(skills)
    decision = {'application_id': 'app-1', 'job_id': 'job-1', 'job_title': 'DS', 'decision': 'REJECTED',
                'manager_notes': '', 'fit_score': 20, 'rejection_reasons': [{
                    'category': 'SKILL_GAP', 'subject': 'Chưa đủ bằng chứng về NLP', 'confirmed': True,
                    'evidence_source': 'HM_ASSESSMENT', '_resolved_skills': ['NLP'], '_normalization_version': version}]}
    monkeypatch.setattr(insights, 'require_job', lambda *a: None)
    monkeypatch.setattr(insights, 'fetch_all_manager_decisions', lambda *a, **kw: [decision])
    monkeypatch.setattr(background, 'job_skills', lambda *a: skills)
    ai = Mock(side_effect=AssertionError('AI must not run during reads'))
    monkeypatch.setattr('src.services.hm_reason_normalizer.resolve_reason_skills', ai)
    schedule = Mock()
    monkeypatch.setattr(background, 'schedule_job', schedule)
    result = insights.get_guidelines_for_job(job_id='job-1', conn=object(), current_user={'id': 'hr', 'role': 'RECRUITER'})
    assert insights.evaluate_candidate_against_hm_history(job_info=result, candidate_gaps=['NLP'])['has_rejection_risk']
    ai.assert_not_called()
    schedule.assert_not_called()


def test_changed_jd_queues_work_without_using_stale_interpretation(monkeypatch):
    monkeypatch.setattr(insights, 'require_job', lambda *a: None)
    monkeypatch.setattr(insights, 'fetch_all_manager_decisions', lambda *a, **kw: [{
        'application_id': 'app-1', 'job_id': 'job-1', 'job_title': 'DS', 'decision': 'REJECTED', 'manager_notes': '',
        'fit_score': 20, 'rejection_reasons': [{'category': 'SKILL_GAP', 'subject': 'Chưa đủ bằng chứng về NLP',
        'confirmed': True, 'evidence_source': 'HM_ASSESSMENT', '_resolved_skills': ['NLP'], '_normalization_version': 'old'}]}])
    monkeypatch.setattr(background, 'job_skills', lambda *a: ['NLP'])
    schedule = Mock()
    monkeypatch.setattr(background, 'schedule_job', schedule)
    result = insights.get_guidelines_for_job(job_id='job-1', conn=object(), current_user={'id': 'hr', 'role': 'RECRUITER'})
    assert not insights.evaluate_candidate_against_hm_history(job_info=result, candidate_gaps=['NLP'])['has_rejection_risk']
    schedule.assert_called_once_with('job-1')


def test_background_releases_db_during_ai_and_saves_with_compare_and_swap(monkeypatch):
    held = []
    conn = Mock()
    cursor = Mock()
    conn.cursor.return_value.__enter__ = Mock(return_value=cursor)
    conn.cursor.return_value.__exit__ = Mock(return_value=False)

    @contextmanager
    def connection():
        held.append(True)
        try:
            yield conn
        finally:
            held.pop()

    original = [{'category': 'SKILL_GAP', 'subject': 'Chưa đủ bằng chứng NLP', 'confirmed': True, 'evidence_source': 'HM_ASSESSMENT'}]
    monkeypatch.setattr('src.core.database.workspace_connection', connection)
    monkeypatch.setattr(background, 'job_skills', lambda *a: ['NLP'])
    monkeypatch.setattr(background, 'rows', lambda *a: [{'id': 'app-1', 'manager_reviewed_at': 'review-version', 'manager_rejection_reasons': original}])

    def interpret(*args, **kwargs):
        assert not held
        return ['NLP']

    monkeypatch.setattr('src.services.hm_reason_normalizer.resolve_reason_skills', interpret)
    background.normalize_job('job-1')
    sql, params = cursor.execute.call_args.args
    assert 'manager_reviewed_at=%s' in sql and 'manager_rejection_reasons=%s' in sql
    assert params[0].adapted[0]['_resolved_skills'] == ['NLP']
    assert params[-1].adapted == original
    assert '_resolved_skills' not in original[0]
