from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from src.models.schemas import ConfirmedCriteria, WeightsConfig
from src.services import target_profile_service as service


def test_sample_contains_only_requirements_and_no_real_candidate_data():
    criteria = ConfirmedCriteria(required_skills=["Python", "NLP"]).model_dump()
    text = service.sample_cv(criteria)
    assert "GIẢ LẬP" in text
    assert "Python" in text and "NLP" in text
    assert "@" not in text


def test_source_fingerprint_changes_with_jd_weights_and_revision():
    job = SimpleNamespace(jd_id="jd", body="Data scientist", weights=WeightsConfig())
    original = service.fingerprint(job, {"criteria": {"required_skills": ["Python"]}, "revision": 1})
    assert original != service.fingerprint(job, {"criteria": {"required_skills": ["Python"]}, "revision": 2})
    job.body = "Different JD"
    assert original != service.fingerprint(job, {"criteria": {"required_skills": ["Python"]}, "revision": 1})


@pytest.mark.parametrize("status,source", [("APPROVED", "current"), ("DRAFT", "old")])
def test_approval_rejects_stale_or_already_approved(monkeypatch, status, source):
    monkeypatch.setattr(service, "one", Mock(side_effect=[{"id": "job"}, {"status": status, "source_fingerprint": source}]))
    monkeypatch.setattr(service, "context", Mock(return_value=(None, None, "current")))
    apply = Mock()
    monkeypatch.setattr(service.job_service, "confirm_criteria", apply)
    with pytest.raises(HTTPException) as error:
        service.approve_profile("job", "profile", Mock(), {"id": "user"})
    assert error.value.status_code == 409
    apply.assert_not_called()


def test_draft_preserves_feedback_but_does_not_change_scoring(monkeypatch):
    job = SimpleNamespace(jd_id="jd", body="Python developer")
    criteria = ConfirmedCriteria(required_skills=["Python"]).model_dump()
    monkeypatch.setattr(service, "context", Mock(return_value=(job, {"confirmed": True, "criteria": criteria, "revision": 1}, "source")))
    monkeypatch.setattr(service, "one", Mock(side_effect=[{"id": "job"}, {"n": 1}, {"id": "profile"}]))
    monkeypatch.setattr(service, "get_guidelines_for_job", Mock(return_value={"guidelines": {
        "total_reviews": 1, "confirmed_reasons": [{"category": "SKILL_GAP", "subject": "NLP", "count": 1}],
        "manager_direct_feedback": ["Private candidate email@example.com"]}}))
    apply = Mock()
    monkeypatch.setattr(service.job_service, "confirm_criteria", apply)
    service.create_profile("job", Mock(), {"id": "user"})
    data = service.one.call_args.args[2][3].adapted
    assert data["criteria"]["required_skills"] == ["Python"]
    assert data["provenance"]["confirmed_feedback"][0]["subject"] == "NLP"
    assert "email@example.com" not in str(data)
    assert "NLP" not in data["sample_cv"]
    apply.assert_not_called()


def test_approval_applies_structured_criteria_only(monkeypatch):
    criteria = ConfirmedCriteria(required_skills=["Python"]).model_dump()
    monkeypatch.setattr(service, "one", Mock(side_effect=[{"id": "job"}, {
        "status": "DRAFT", "source_fingerprint": "current", "data": {
            "criteria": criteria, "sample_cv": "Never score this prose"}}, {"status": "APPROVED"}]))
    monkeypatch.setattr(service, "context", Mock(side_effect=[(None, None, "current"), (None, None, "applied")]))
    monkeypatch.setattr(service, "execute", Mock())
    apply = Mock(return_value={"revision": 2})
    monkeypatch.setattr(service.job_service, "confirm_criteria", apply)
    result = service.approve_profile("job", "profile", Mock(), {"id": "user"})
    assert apply.call_args.args[1].required_skills == ["Python"]
    assert result["criteria"]["revision"] == 2
