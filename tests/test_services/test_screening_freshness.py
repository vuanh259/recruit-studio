from types import SimpleNamespace

import pytest



from src.services import screening_service
from src.services.document_processing_pipeline import PARSER_VERSION
from src.services.matching_service import SCORING_VERSION


@pytest.mark.parametrize('change,expected_stale', [
    (None, False),
    ('cv_snapshot', True),
    ('jd_snapshot', True),
    ('weights', True),
    ('scoring_version', True),
    ('cv_parser', True),
])
def test_reused_cv_from_other_model_is_fresh_unless_scoring_inputs_change(monkeypatch, change, expected_stale):
    weights = {'required_skills': 0.7, 'relevant_experience': 0.3}
    run = {
        'job_id': 'job', 'resume_id': 'resume',
        'structured_cv_id': 'cv', 'structured_jd_id': 'jd',
        'scoring_config': weights.copy(), 'scoring_version': SCORING_VERSION,
    }
    current = {'weights': weights.copy()}
    cv = {'id': 'cv', 'parser_version': PARSER_VERSION, 'model': 'previous-parser-model'}
    jd = {'id': 'jd', 'parser_version': 'hr-confirmed-v1', 'model': 'human'}
    if change == 'cv_snapshot':
        cv['id'] = 'new-cv'
    elif change == 'jd_snapshot':
        jd['id'] = 'new-jd'
    elif change == 'weights':
        current['weights'] = {'required_skills': 0.6, 'relevant_experience': 0.4}
    elif change == 'scoring_version':
        run['scoring_version'] = 'hybrid-fit-previous'
    elif change == 'cv_parser':
        cv['parser_version'] = 'previous-parser-version'

    monkeypatch.setattr(screening_service, 'one', lambda *_args: current)
    monkeypatch.setattr(screening_service, 'rows', lambda _conn, query, _args:
                        [cv] if 'FROM structured_cv' in query else [jd])
    monkeypatch.setattr(screening_service, 'get_settings', lambda:
                        SimpleNamespace(active_model_name='current-analyzer-model'))

    assert screening_service.screening_is_stale(run, object()) is expected_stale
    assert screening_service.screening_is_stale(run, object(), evidence_only=True) is (
        change in ('cv_snapshot', 'jd_snapshot', 'weights')
    )


def test_color_tier_follows_recommendation_and_falls_back_to_score():
    from src.services.screening_service import tier_for

    assert tier_for("REVIEW", 68) == "tier-potential"
    assert tier_for("INTERVIEW", 72) == "tier-interview"
    assert tier_for("NOT_RECOMMENDED", 60) == "tier-low"
    assert tier_for("STRONG_MATCH", 90) == "tier-high"
    assert tier_for(None, 90) == "tier-high"
    assert tier_for(None, 68) == "tier-low"


def test_confirmed_jd_is_not_permanently_stale(monkeypatch):
    run = {
        "job_id": "job-1",
        "resume_id": "resume-1",
        "structured_jd_id": "structured-jd-1",
        "structured_cv_id": "structured-cv-1",
        "scoring_config": {"required_skills": 1.0},
        "scoring_version": SCORING_VERSION,
    }

    monkeypatch.setattr(screening_service, "one", lambda *_args, **_kwargs: {
        "weights": {"required_skills": 1.0},
    })

    def fake_rows(_conn, statement, _args):
        if "FROM jds" in statement:
            return [{"id": "structured-jd-1", "parser_version": "hr-confirmed-v1", "model": "human"}]
        return [{"id": "structured-cv-1", "parser_version": PARSER_VERSION, "model": "model-1"}]

    monkeypatch.setattr(screening_service, "rows", fake_rows)
    monkeypatch.setattr(screening_service, "get_settings", lambda: SimpleNamespace(active_model_name="model-1"))

    assert screening_service.screening_is_stale(run, object()) is False
