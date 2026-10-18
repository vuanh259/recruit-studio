"""Real schema/service integration, only on TEST_DATABASE_URL's disposable schema."""
from uuid import UUID

import pytest
from fastapi import HTTPException

from benchmark.workflow_database import seed_application, seed_users
from src.models.schemas import ForwardToManagerRequest, InterviewScoreSubmit, ManagerDecisionRequest
from src.services import decision_evidence, interview_service, screening_service
from src.services.db_utils import one, rows


def test_structured_scorecard_and_manager_rationale_persist_with_audit(pg_db):
    users = seed_users(pg_db)
    context = {'case_id': 'evidence-qa', 'jd_id': 'API-qa',
               'questions': [{'level': 1, 'criterion': 'API testing', 'question': 'Explain how you tested a failed request.'}]}
    app = seed_application(pg_db, context, users)
    question = interview_service.get_interview_questions(app, pg_db)[0]
    # Legacy records stay visibly unverified rather than receiving invented answers.
    assert question['evaluation_evidence'] == {}
    assert question['evidence_warnings'] == ['INTERVIEW_NOT_SCORED']
    evidence = {'answer_excerpt': 'I reproduced the failed request and tested the rollback.',
                'observation': 'Described rollback verification', 'score_reason': 'Explained the test sequence', 'follow_up': 'Ask about concurrency'}
    score = interview_service.submit_interview_score(question['id'], InterviewScoreSubmit(
        score=4, notes='Recorded in QA only', evaluation_evidence=evidence), pg_db, users['recruiter']['id'])
    assert score['evaluation_evidence'] == evidence and not score['evidence_warnings']
    screening_service.forward_application_to_manager(app, ForwardToManagerRequest(notes='QA handoff'), pg_db, users['recruiter']['id'])
    response = screening_service.submit_manager_decision(app, ManagerDecisionRequest(decision='ACCEPTED', rationale={
        'criterion': 'API testing', 'evidence_source': 'INTERVIEW', 'interview_id': question['id'],
        'evidence': evidence['answer_excerpt'], 'assessment': 'Concrete test sequence was recorded',
        'next_step': 'Verify against an actual project example'}), pg_db, users['manager']['id'])
    saved = one(pg_db, 'SELECT manager_rationale FROM job_applications WHERE id=%s', (app,))['manager_rationale']
    assert saved == response['manager_rationale'] and saved['evidence_verified']
    assert not response['evidence_warnings']
    audit = rows(pg_db, 'SELECT decision_context FROM application_status_history WHERE application_id=%s '
                 'AND decision_context <> %s::jsonb', (app, '{}'))
    assert len(audit) == 1 and audit[0]['decision_context']['rationale'] == saved
    other = seed_application(pg_db, {**context, 'case_id': 'other-evidence-qa'}, users)
    request = ManagerDecisionRequest(decision='ACCEPTED', rationale={
        **{key: saved[key] for key in ('criterion', 'evidence_source', 'evidence', 'assessment', 'next_step')},
        'interview_id': UUID(str(question['id']))})
    with pytest.raises(HTTPException) as caught:
        decision_evidence.verified_manager_rationale(other, {'resume_id': saved['source_resume_id']}, request.rationale, pg_db)
    assert caught.value.status_code == 404
