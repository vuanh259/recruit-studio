"""Resolve evidence to this application's saved inputs; never validate a hiring verdict."""
from fastapi import HTTPException

from src.core.evidence_quality import interview_evidence_warnings
from src.services.db_utils import one
from src.services.evidence_validator import evidence_exists_in_source


def verified_manager_rationale(application_id, app, rationale, conn):
    if rationale is None:
        return {}
    value = rationale.model_dump(mode='json')
    value.update(evidence_verified=False, verification_scope='literal_source_presence_only',
                 source_resume_id=str(app['resume_id']), source_warnings=[])
    if rationale.evidence_source == 'CV':
        source = one(conn, 'SELECT id,extracted_text FROM structured_cv WHERE resume_id=%s '
                     'ORDER BY revision DESC LIMIT 1', (str(app['resume_id']),), 'Chưa có nội dung CV để đối chiếu')
        if not evidence_exists_in_source(rationale.evidence, source['extracted_text']):
            raise HTTPException(422, 'Trích dẫn không xuất hiện trong CV của hồ sơ này')
        value.update(evidence_verified=True, source_cv_id=str(source['id']))
    elif rationale.evidence_source == 'INTERVIEW':
        source = one(conn, 'SELECT id,question,score,notes,evaluation_evidence,updated_at FROM interview_evaluations '
                     'WHERE id=%s AND application_id=%s AND score IS NOT NULL FOR SHARE',
                     (str(rationale.interview_id), str(application_id)), 'Không tìm thấy câu phỏng vấn đã chấm của hồ sơ này')
        recorded = source.get('evaluation_evidence') or {}
        text = '\n'.join([source.get('notes') or '', recorded.get('answer_excerpt', ''), recorded.get('observation', '')])
        if not evidence_exists_in_source(rationale.evidence, text):
            raise HTTPException(422, 'Trích dẫn không có trong câu trả lời/quan sát phỏng vấn đã lưu')
        value.update(evidence_verified=True, source_question=source['question'],
                     source_score=source['score'], source_updated_at=str(source.get('updated_at') or ''),
                     source_warnings=interview_evidence_warnings(source['score'], recorded))
    return value
