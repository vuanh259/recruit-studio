from unittest.mock import Mock

from src.services import hm_reason_normalizer as normalizer
from src.services.manager_decision_insights_service import evaluate_candidate_against_hm_history


def test_nlp_free_text_maps_to_current_jd_and_flags_only_missing_skill(monkeypatch):
    reason = 'Thiếu thông tin chi tiết về các dự án hoặc kỹ năng chuyên sâu liên quan đến NLP theo yêu cầu.'
    llm = Mock()
    llm.with_structured_output.return_value.invoke.return_value = {
        'matches': [{'criterion': 'NLP', 'issue': 'insufficient_evidence', 'quote': 'liên quan đến NLP', 'confidence': 0.97}]}
    monkeypatch.setattr('src.services.llm.get_llm', lambda **kwargs: llm)
    normalizer._interpret.cache_clear()
    resolved = normalizer.resolve_reason_skills(reason, ['NLP', 'Python'])
    assert resolved == ['NLP']
    info = {'guidelines': {'confirmed_reasons': [{'subject': reason, 'category': 'SKILL_GAP', 'resolved_skills': resolved}]}}
    risk = evaluate_candidate_against_hm_history(job_info=info, candidate_gaps=['NLP'])
    assert risk['matched_risk_factors'] == ['NLP']
    assert not evaluate_candidate_against_hm_history(job_info=info, candidate_gaps=['Python'])['has_rejection_risk']


def test_unverified_model_mappings_are_ignored(monkeypatch):
    llm = Mock()
    llm.with_structured_output.return_value.invoke.return_value = {'matches': [
        {'criterion': 'Java', 'issue': 'missing', 'quote': 'NLP', 'confidence': 1},
        {'criterion': 'NLP', 'issue': 'missing', 'quote': 'invented quote', 'confidence': 1},
        {'criterion': 'NLP', 'issue': 'missing', 'quote': 'NLP', 'confidence': 0.5},
        {'criterion': 'NLP', 'issue': 'supported', 'quote': 'NLP', 'confidence': 1},
    ]}
    monkeypatch.setattr('src.services.llm.get_llm', lambda **kwargs: llm)
    normalizer._interpret.cache_clear()
    assert normalizer.resolve_reason_skills('Chưa đủ bằng chứng NLP', ['NLP']) == []


def test_provider_failure_leaves_exact_matching_available(monkeypatch):
    monkeypatch.setattr('src.services.llm.get_llm', Mock(side_effect=RuntimeError('offline')))
    normalizer._interpret.cache_clear()
    assert normalizer.resolve_reason_skills('Chưa đủ bằng chứng NLP', ['NLP']) == []
