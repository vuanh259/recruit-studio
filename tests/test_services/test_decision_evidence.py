from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from src.core.evidence_quality import interview_evidence_warnings, manager_evidence_warnings
from src.models.schemas import InterviewScoreSubmit, ManagerDecisionRequest, ManagerRationale
from src.services import decision_evidence, interview_service


def rationale(**changes):
    return ManagerRationale.model_validate({
        'criterion': 'Thiết kế API', 'evidence_source': 'HM_ASSESSMENT', 'evidence': 'Quan sát trong trao đổi',
        'assessment': 'Cần kiểm tra thêm ví dụ công việc', 'next_step': 'Hỏi ví dụ triển khai thực tế', **changes,
    })


def test_score_does_not_prove_evidence_and_unknown_is_not_zero():
    assert interview_evidence_warnings(None, {}) == ['INTERVIEW_NOT_SCORED']
    assert 'MISSING_INTERVIEW_ANSWER' in interview_evidence_warnings(5, {})
    assert 'HIGH_SCORE_NEEDS_OBSERVATION' in interview_evidence_warnings(5, {'answer_excerpt': 'Có', 'score_reason': 'Đạt'})
    assert not interview_evidence_warnings(1, {'answer_excerpt': 'Chưa giải thích được', 'score_reason': 'Chưa nêu cách kiểm tra'})


def test_filled_fields_are_only_structurally_complete_not_semantically_approved():
    evidence = {'answer_excerpt': 'example', 'observation': 'example', 'score_reason': 'example'}
    assert interview_evidence_warnings(5, evidence) == []
    assert ManagerDecisionRequest(decision='ACCEPTED', rationale=rationale()).decision == 'ACCEPTED'
    assert manager_evidence_warnings({}) == ['LEGACY_DECISION_WITHOUT_STRUCTURED_EVIDENCE']


@pytest.mark.parametrize('field', ['criterion', 'evidence', 'assessment', 'next_step'])
def test_blank_structured_rationale_is_invalid(field):
    with pytest.raises(ValidationError):
        rationale(**{field: '  '})


def test_interview_requires_question_id_and_legacy_api_remains_supported():
    with pytest.raises(ValidationError):
        rationale(evidence_source='INTERVIEW')
    assert ManagerDecisionRequest(decision='REJECTED', notes='Recorded observation').rationale is None
    assert ManagerDecisionRequest(decision='REJECTED', rationale=rationale()).rationale is not None


def test_cv_quote_is_checked_against_this_resume(monkeypatch):
    resume, snapshot = uuid4(), uuid4()
    def source(_conn, query, params, _message):
        assert 'WHERE resume_id=%s' in query and params == (str(resume),)
        return {'id': snapshot, 'extracted_text': 'Built an API using Python and SQL.'}
    monkeypatch.setattr(decision_evidence, 'one', source)
    app = {'resume_id': resume}
    verified = decision_evidence.verified_manager_rationale(uuid4(), app,
        rationale(evidence_source='CV', evidence='Built an API using Python and SQL.'), object())
    assert verified['evidence_verified'] and verified['source_cv_id'] == str(snapshot)
    with pytest.raises(HTTPException) as caught:
        decision_evidence.verified_manager_rationale(uuid4(), app,
            rationale(evidence_source='CV', evidence='Invented Kubernetes production experience'), object())
    assert caught.value.status_code == 422


def test_interview_quote_uses_scored_same_application_and_preserves_missing_evidence_warnings(monkeypatch):
    app_id, question_id = uuid4(), uuid4()
    def source(_conn, query, params, _message):
        assert 'application_id=%s' in query and 'score IS NOT NULL' in query
        assert params == (str(question_id), str(app_id))
        return {'question': 'How did you test?', 'score': 5, 'notes': 'I used unit tests', 'evaluation_evidence': {}}
    monkeypatch.setattr(decision_evidence, 'one', source)
    result = decision_evidence.verified_manager_rationale(app_id, {'resume_id': uuid4()},
        rationale(evidence_source='INTERVIEW', interview_id=question_id, evidence='I used unit tests'), object())
    assert result['evidence_verified']
    assert 'MISSING_INTERVIEW_ANSWER' in manager_evidence_warnings(result)
    with pytest.raises(HTTPException):
        decision_evidence.verified_manager_rationale(app_id, {'resume_id': uuid4()},
            rationale(evidence_source='INTERVIEW', interview_id=question_id, evidence='Invented answer'), object())


def test_own_assessment_is_not_source_verified_and_no_ai_is_called():
    result = decision_evidence.verified_manager_rationale(uuid4(), {'resume_id': uuid4()}, rationale(), None)
    assert not result['evidence_verified']
    assert manager_evidence_warnings(result) == ['MANAGER_OBSERVATION_NOT_SOURCE_VERIFIED']


def test_client_cannot_self_certify_manager_evidence():
    request = ManagerRationale.model_validate({**rationale().model_dump(), 'evidence_verified': True, 'source_cv_id': str(uuid4())})
    saved = decision_evidence.verified_manager_rationale(uuid4(), {'resume_id': uuid4()}, request, None)
    assert saved['evidence_verified'] is False and 'source_cv_id' not in saved


def test_unauthorized_manager_is_denied_before_any_evidence_read(monkeypatch):
    from src.services import screening_service
    uid = str(uuid4())
    monkeypatch.setattr(screening_service, 'one', lambda _conn, sql, *_args:
                        {'forwarded_to_manager': False} if 'job_applications' in sql else {'role': 'HIRING_MANAGER'})
    def unexpected_read(*_args):
        raise AssertionError('Evidence must not be read before access is allowed')
    monkeypatch.setattr(decision_evidence, 'verified_manager_rationale', unexpected_read)
    with pytest.raises(HTTPException) as caught:
        screening_service.submit_manager_decision(uuid4(), ManagerDecisionRequest(decision='ACCEPTED', rationale=rationale()), None, uid)
    assert caught.value.status_code == 403


def test_score_persists_structured_evidence_without_changing_score_or_notes(monkeypatch):
    actor, question_id = uuid4(), uuid4()
    payload = InterviewScoreSubmit(score=4, notes='Additional note', evaluation_evidence={
        'answer_excerpt': '  Tested rollback  ', 'observation': 'Showed test result', 'score_reason': 'Explained a failure case'})
    def save(_conn, query, params, _message):
        assert 'evaluation_evidence=%s' in query
        assert params[:3] == (4, 'Additional note', actor)
        assert params[3].adapted['answer_excerpt'] == 'Tested rollback'
        return {'id': question_id, 'score': params[0], 'notes': params[1], 'evaluation_evidence': params[3].adapted,
                'updated_at': datetime.now(UTC)}
    monkeypatch.setattr(interview_service, 'one', save)
    saved = interview_service.submit_interview_score(question_id, payload, object(), actor)
    assert saved['score'] == 4 and saved['evidence_warnings'] == []
