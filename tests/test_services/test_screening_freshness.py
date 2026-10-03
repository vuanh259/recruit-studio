from types import SimpleNamespace

from src.services import screening_service
from src.services.document_processing_pipeline import PARSER_VERSION
from src.services.matching_service import SCORING_VERSION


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
