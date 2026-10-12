import json
from contextlib import contextmanager
from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.models.schemas import ManagerDecisionRequest, ScreeningDetailResponse
from src.services import manager_decision_insights_service as service


def decision(**overrides):
    result = dict(application_id="app-1", job_id="job-1", job_title="Engineer", department="AI",
                  decision="REJECTED", fit_score=95.0, manager_notes="Mức lương chưa phù hợp",
                  manager_reviewed_at="2026-10-05T10:00:00Z", rejection_reasons=[], gaps=["Docker"])
    return dict(result, **overrides)


def reason(subject="Kubernetes", category="SKILL_GAP"):
    return {"category": category, "subject": subject, "evidence": "Đã hỏi phỏng vấn; chưa giải thích được cách triển khai.",
            "evidence_source": "INTERVIEW", "confirmed": True, "evidence_verified": False, "source_cv_id": None}


def test_ai_gaps_and_vague_notes_never_become_hm_reasons():
    summary = service.aggregate_decisions([decision()])
    g = summary["guidelines_by_job"]["job-1"]
    assert g["confirmed_reasons"] == []
    assert g["top_rejection_reasons"] == []
    assert g["hr_screening_rules"] == []
    assert g["unstructured_rejection_count"] == 1
    assert g["manager_direct_feedback"] == ["Mức lương chưa phù hợp"]


def test_confirmed_reasons_deduplicate_per_application_and_keep_evidence():
    summary = service.aggregate_decisions([
        decision(rejection_reasons=[reason(), reason("kubernetes")]),
        decision(application_id="app-2", rejection_reasons=[reason()]),
        decision(application_id="app-3", decision="ACCEPTED", rejection_reasons=[reason()]),
    ])
    g = summary["guidelines_by_job"]["job-1"]
    assert g["confirmed_reasons"][0]["count"] == 2
    assert len(g["confirmed_reasons"][0]["examples"]) == 2
    assert g["accepted_count"] == 1
    assert not any("tối thiểu" in r for r in g["hr_screening_rules"])


def test_identical_titles_do_not_merge_jds():
    summary = service.aggregate_decisions([decision(), decision(application_id="app-2", job_id="job-2")])
    assert len(summary["guidelines_by_job"]) == 2
    assert all(g["total_reviews"] == 1 for g in summary["guidelines_by_job"].values())


def test_unknown_decision_is_not_a_manager_rejection():
    assert service.aggregate_decisions([decision(decision="PENDING")])["meta"]["total_decisions"] == 0


@pytest.mark.parametrize("gap,expected", [("Thiếu: Kubernetes", True), ("kubernetes", True), ("k8s", True), ("", False), ("Thiếu:", False), ("R", False), ("Java", False)])
def test_matching_is_conservative_and_never_a_score_threshold(gap, expected):
    summary = service.aggregate_decisions([decision(rejection_reasons=[reason(), reason("JavaScript"), reason("RAG")])])
    result = service.evaluate_candidate_against_hm_history(job_info={"guidelines": summary["guidelines_by_job"]["job-1"]}, candidate_gaps=[gap])
    assert result["has_rejection_risk"] is expected
    assert result["score_risk"] is False
    assert result["risk_level"] in ("REVIEW", "UNKNOWN")


def test_alias_matching_increases_recall_without_sacrificing_precision():
    summary = service.aggregate_decisions([
        decision(rejection_reasons=[
            reason("Golang"),
            reason("PostgreSQL"),
            reason("React"),
        ])
    ])
    job_info = {"guidelines": summary["guidelines_by_job"]["job-1"]}
    # Aliases match (High Recall)
    assert service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["go"])["has_rejection_risk"] is True
    assert service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["postgres"])["has_rejection_risk"] is True
    assert service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["reactjs"])["has_rejection_risk"] is True
    # Non-matching distinct skills do NOT match (High Precision)
    assert service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["google"])["has_rejection_risk"] is False
    assert service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["mysql"])["has_rejection_risk"] is False


def test_other_reason_does_not_assert_a_cv_skill_gap():
    summary = service.aggregate_decisions([decision(rejection_reasons=[reason("Salary", "OTHER")])])
    result = service.evaluate_candidate_against_hm_history(job_info={"guidelines": summary["guidelines_by_job"]["job-1"]}, candidate_gaps=["Salary"])
    assert result["has_rejection_risk"] is False
    assert result["screening_rules"]


@pytest.mark.parametrize("role,clause", [("RECRUITER", "j.recruiter_id=%s"), ("HIRING_MANAGER", "a.forwarded_to_user_id=%s")])
def test_database_query_filters_access_and_only_explicit_manager_decisions(monkeypatch, role, clause):
    captured = []
    monkeypatch.setattr(service, "rows", lambda conn, query, params: captured.append((query, params)) or [])
    service.fetch_all_manager_decisions(object(), {"id": "actor", "role": role}, job_id="jd")
    query, params = captured[0]
    assert clause in query and params == ("actor", "jd")
    assert "a.manager_decision IN ('ACCEPTED', 'REJECTED')" in query
    assert "OR (a.forwarded_to_manager" not in query
    assert "completed_at <= a.manager_reviewed_at" in query
    assert "j.deleted_at IS NULL" in query


def test_missing_identity_fails_closed():
    assert service.fetch_all_manager_decisions(None) == []
    assert service.fetch_all_manager_decisions(None, {"role": "CANDIDATE"}) == []


def test_guidance_checks_job_access_and_excludes_self(monkeypatch):
    access = MagicMock()
    monkeypatch.setattr(service, "require_job", access)
    monkeypatch.setattr(service, "fetch_all_manager_decisions", lambda *a, **kw: [decision()])
    user = {"id": "hr", "role": "RECRUITER"}
    result = service.get_guidelines_for_job(job_id="job-1", conn=None, current_user=user, exclude_application_id="app-1")
    assert result["guidelines"] is None
    access.assert_called_once_with(None, "job-1", user)
    access.side_effect = HTTPException(404)
    with pytest.raises(HTTPException):
        service.get_guidelines_for_job(job_id="job-2", conn=None, current_user=user)


def test_cached_guidance_excludes_each_current_application(monkeypatch):
    monkeypatch.setattr(service, "require_job", lambda *args: None)
    fetch = MagicMock(return_value=[decision(rejection_reasons=[reason("Java")])])
    monkeypatch.setattr(service, "fetch_all_manager_decisions", fetch)
    user = {"id": "hr", "role": "RECRUITER"}
    cache = {}
    own = service.get_guidelines_for_job(job_id="job-1", conn=None, current_user=user,
                                         exclude_application_id="app-1", decision_cache=cache)
    other = service.get_guidelines_for_job(job_id="job-1", conn=None, current_user=user,
                                           exclude_application_id="app-2", decision_cache=cache)
    assert own["guidelines"] is None
    assert other["guidelines"]["confirmed_reasons"][0]["subject"] == "Java"
    fetch.assert_called_once()


def test_hm_assessment_allows_optional_evidence_but_cv_requires_quote():
    from src.models.schemas import ManagerRejectionReason

    result = ManagerRejectionReason(category="SKILL_GAP", subject="Java", evidence_source="HM_ASSESSMENT", confirmed=True)
    assert result.evidence == ""
    with pytest.raises(ValidationError):
        ManagerRejectionReason(category="SKILL_GAP", subject="Java", evidence_source="CV", confirmed=True)


@pytest.mark.parametrize("review", [None, "accepted", "rejected"])
@pytest.mark.parametrize("matched", [True, False, None])
@pytest.mark.parametrize("preferred", [True, False])
def test_grouped_skill_flags_respect_scope_review_and_unknown_match(review, matched, preferred):
    from src.services.screening_service import hm_warning_labels

    label = "Kỹ năng ưu tiên" if preferred else "Kỹ năng bắt buộc"
    assessments = [None, {"requirement": "Docker", "matched": matched, "required": not preferred},
                   {"requirement": "Java", "matched": False, "required": preferred}, {"matched": False}]
    criterion = {"label": label, "state": "warn", "recruiter_review": review}
    result = hm_warning_labels([criterion], assessments, ["Docker", "Java", "Docker"])
    expected = [f"Thiếu {label.lower()}: Docker"] if matched is False and review != "accepted" else []
    assert result == expected
    assert assessments[1]["matched"] is matched


@pytest.mark.parametrize("subject,gap", [("C++", "C"), ("C#", "C++"), ("SQL", "NoSQL"), ("Java", "JavaScript"), ("Go", "Google")])
def test_near_skill_names_never_inherit_hm_rejection(subject, gap):
    info = {"guidelines": {"confirmed_reasons": [{"subject": subject, "category": "SKILL_GAP"}], "rejected_count": 1}}
    assert not service.evaluate_candidate_against_hm_history(job_info=info, candidate_gaps=[gap])["has_rejection_risk"]


def test_unicode_normalization_does_not_change_skill_matching():
    import unicodedata

    subject = unicodedata.normalize("NFD", "Kỹ năng: Java")
    info = {"guidelines": {"confirmed_reasons": [{"subject": subject, "category": "SKILL_GAP"}], "rejected_count": 1}}
    assert service.evaluate_candidate_against_hm_history(job_info=info, candidate_gaps=["Java"])["has_rejection_risk"]


def test_decision_cache_is_scoped_to_user_not_only_job(monkeypatch):
    monkeypatch.setattr(service, "require_job", lambda *args: None)
    fetch = MagicMock(side_effect=[[decision(rejection_reasons=[reason("Java")])], []])
    monkeypatch.setattr(service, "fetch_all_manager_decisions", fetch)
    cache = {}
    first = service.get_guidelines_for_job(job_id="job-1", conn=None, current_user={"id": "hr-a", "role": "RECRUITER"}, decision_cache=cache)
    second = service.get_guidelines_for_job(job_id="job-1", conn=None, current_user={"id": "hm-b", "role": "HIRING_MANAGER"}, decision_cache=cache)
    assert first["guidelines"]["confirmed_reasons"][0]["subject"] == "Java"
    assert second["guidelines"] is None
    assert fetch.call_count == 2


def test_json_replacement_failure_preserves_previous_file(tmp_path, monkeypatch):
    path = tmp_path / "summary.json"
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(service, "SUMMARY_JSON_FILE", path)
    service.save_summary_to_file({"version": "old"})
    monkeypatch.setattr(service.os, "replace", MagicMock(side_effect=OSError("disk failure")))
    with pytest.raises(OSError):
        service.save_summary_to_file({"version": "new"})
    assert json.loads(path.read_text()) == {"version": "old"}
    assert list(tmp_path.glob("*.tmp")) == []


def test_export_locks_before_reading_and_uses_a_new_connection(monkeypatch):
    from src.core import database
    events = []
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value.execute.side_effect = lambda *a: events.append("lock")

    @contextmanager
    def connection():
        events.append("open")
        yield conn
        events.append("close")

    monkeypatch.setattr(database, "workspace_connection", connection)
    monkeypatch.setattr(service, "fetch_all_manager_decisions", lambda c, **kw: events.append("read") or [])
    monkeypatch.setattr(service, "save_summary_to_file", lambda data: events.append("write"))
    service.sync_and_save_decisions()
    assert events == ["open", "lock", "read", "write", "close"]


def test_validation_rejects_empty_or_misassigned_reasons():
    with pytest.raises(ValidationError):
        ManagerDecisionRequest(decision="REJECTED", notes=" ")
    with pytest.raises(ValidationError):
        ManagerDecisionRequest(decision="REJECTED", rejection_reasons=[dict(reason(), evidence=" ")])
    with pytest.raises(ValidationError):
        ManagerDecisionRequest(decision="ACCEPTED", rejection_reasons=[reason()])
    assert ManagerDecisionRequest(decision="REJECTED", notes="Legacy note").rejection_reasons == []


@pytest.fixture
def insights_client(monkeypatch):
    from src.core.auth import get_authenticated_user
    from src.core.database import get_db
    from src.main import app
    user = {"id": str(uuid4()), "role": "HIRING_MANAGER"}
    connection = MagicMock()
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_authenticated_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: connection
    monkeypatch.setattr(service, "refresh_summary_after_commit", lambda: None)
    try:
        with TestClient(app) as client:
            yield client, user, connection
    finally:
        app.dependency_overrides = previous


def test_summary_route_passes_identity_and_has_no_title_lookup_endpoint(insights_client, monkeypatch):
    client, user, conn = insights_client
    loader = MagicMock(return_value=service.aggregate_decisions([]))
    monkeypatch.setattr(service, "load_decision_summary", loader)
    assert client.get("/api/v1/manager-insights/summary").status_code == 200
    loader.assert_called_once_with(conn, user)
    assert client.post("/api/v1/manager-insights/evaluate", json={"job_title": "Engineer"}).status_code == 404
    assert client.post("/api/v1/manager-insights/sync").status_code == 403


def test_manual_export_failure_is_visible_to_hr(insights_client, monkeypatch):
    client, user, _ = insights_client
    user["role"] = "RECRUITER"
    monkeypatch.setattr(service, "sync_and_save_decisions", MagicMock(side_effect=OSError("disk full")))
    assert client.post("/api/v1/manager-insights/sync").status_code == 503


def test_export_runs_after_commit_and_never_after_rollback(insights_client, monkeypatch):
    from src.core.access import authorize_resource
    from src.core.database import get_db
    from src.main import app
    from src.services import screening_service
    client, user, _ = insights_client
    events = []

    def connection():
        yield MagicMock()
        events.append("commit")

    app.dependency_overrides[get_db] = connection
    app.dependency_overrides[authorize_resource] = lambda: user
    monkeypatch.setattr(service, "refresh_summary_after_commit", lambda: events.append("export"))
    monkeypatch.setattr(screening_service, "submit_manager_decision", lambda aid, *a: {
        "application_id": str(aid), "decision": "ACCEPTED", "reviewed_at": datetime.now(UTC),
    })
    response = client.post(f"/api/v1/applications/{uuid4()}/manager-decision", json={"decision": "ACCEPTED"})
    assert response.status_code == 200
    assert events == ["commit", "export"]

    def rollback():
        yield MagicMock()
        events.append("rollback")
        raise RuntimeError("commit failed")

    events.clear()
    app.dependency_overrides[get_db] = rollback
    with pytest.raises(RuntimeError, match="commit failed"):
        client.post(f"/api/v1/applications/{uuid4()}/manager-decision", json={"decision": "ACCEPTED"})
    assert events == ["rollback"]


def test_screening_response_keeps_guidance_fields():
    assert {"hm_learned_guidelines", "hm_rejection_risk", "manager_rejection_reasons"} <= ScreeningDetailResponse.model_fields.keys()


def test_screening_api_serializes_guidance(insights_client, monkeypatch):
    from src.core.access import authorize_resource
    from src.main import app
    from src.services import screening_service

    client, user, _ = insights_client
    app.dependency_overrides[authorize_resource] = lambda: user
    aid = str(uuid4())
    detail = dict(application_id=aid, screening_result_id=str(uuid4()), scoring_version="test", scoring_config={},
                  screening_stale=False, candidate_name="Test", candidate_email="test@example.com", job_title="Engineer",
                  fit_score=70, adjusted_score=70, match_tier="tier-potential", recruiter_status="PENDING",
                  cv_text="CV", jd_body="JD", criteria=[], gaps=[], strengths=[],
                  hm_rejection_risk={"risk_level": "UNKNOWN"}, hm_learned_guidelines={"matched_by": "job_id"},
                  manager_rejection_reasons=[reason()])
    getter = MagicMock(return_value=detail)
    monkeypatch.setattr(screening_service, "get_screening_detail", getter)
    response = client.get(f"/api/v1/applications/{aid}/screening")
    assert response.status_code == 200
    assert response.json()["hm_rejection_risk"] == {"risk_level": "UNKNOWN"}
    assert response.json()["manager_rejection_reasons"] == [reason()]
    assert getter.call_args.kwargs["current_user"] == user


@pytest.mark.parametrize("choice", ["REJECTED", "ACCEPTED", "PENDING"])
def test_decision_saves_confirmed_reasons_and_clears_them_on_reversal(monkeypatch, choice):
    from src.services import screening_service

    uid, aid = str(uuid4()), str(uuid4())
    replies = iter([
        {"forwarded_to_manager": True, "forwarded_to_user_id": uid, "recruiter_status": "REJECT"},
        {"role": "HIRING_MANAGER"}, {"created_at": datetime.now(UTC)},
    ])
    queries = []

    def one(_conn, statement, params=(), *_args):
        queries.append((statement, params))
        return next(replies)

    writer = MagicMock()
    monkeypatch.setattr(screening_service, "one", one)
    monkeypatch.setattr(screening_service, "execute", writer)
    payload = ManagerDecisionRequest(decision=choice, notes="HM note", rejection_reasons=[reason()] if choice == "REJECTED" else [])
    screening_service.submit_manager_decision(aid, payload, object(), uid)
    assert writer.call_args.args[2][-2].adapted == ([reason()] if choice == "REJECTED" else [])
    audit = queries[-1][1][4]
    assert (reason()["evidence"] in audit) is (choice == "REJECTED")


def test_legacy_feedback_is_retained_but_not_learned():
    legacy = {"category": "SKILL_GAP", "subject": "Kubernetes", "evidence": "Old note"}
    summary = service.aggregate_decisions([decision(rejection_reasons=[legacy])])
    assert summary["recent_decisions"][0]["rejection_reasons"] == [legacy]
    assert summary["guidelines_by_job"]["job-1"]["confirmed_reasons"] == []
    assert summary["guidelines_by_job"]["job-1"]["unstructured_rejection_count"] == 1


@pytest.mark.parametrize("source,confirmed", [("LEGACY", True), ("INTERVIEW", False)])
def test_new_rejection_requires_an_explicit_source_and_confirmation(source, confirmed):
    with pytest.raises(ValidationError):
        ManagerDecisionRequest(decision="REJECTED", rejection_reasons=[dict(reason(), evidence_source=source, confirmed=confirmed)])


@pytest.mark.parametrize("quote,valid", [("Deploy Docker", True), ("Deploy Kubernetes", False), ("bạn", False)])
def test_cv_quote_checked_before_any_decision_write(monkeypatch, quote, valid):
    from src.services import screening_service

    uid, aid, cv_id, resume_id = [str(uuid4()) for _ in range(4)]

    def one(_conn, statement, params=(), *_args):
        if "FOR UPDATE" in statement:
            return {"forwarded_to_manager": True, "forwarded_to_user_id": uid, "recruiter_status": "PENDING", "resume_id": resume_id}
        if "FROM users" in statement:
            return {"role": "HIRING_MANAGER"}
        if "FROM structured_cv" in statement:
            assert params == (cv_id, resume_id)
            return {"extracted_text": "Deploy\n Docker; ban"}
        return {"created_at": datetime.now(UTC)}

    monkeypatch.setattr(screening_service, "one", one)
    monkeypatch.setattr(screening_service, "latest_run", lambda *_: {"structured_cv_id": cv_id})
    writer = MagicMock()
    monkeypatch.setattr(screening_service, "execute", writer)
    payload = ManagerDecisionRequest(decision="REJECTED", rejection_reasons=[dict(reason(), evidence=quote, evidence_source="CV", evidence_verified=True)])
    if valid:
        screening_service.submit_manager_decision(aid, payload, object(), uid)
        saved = writer.call_args.args[2][-2].adapted[0]
        assert saved["evidence_verified"] is True
        assert saved["source_cv_id"] == cv_id
    else:
        with pytest.raises(HTTPException) as exc:
            screening_service.submit_manager_decision(aid, payload, object(), uid)
        assert exc.value.status_code == 422
        writer.assert_not_called()


def test_non_cv_evidence_cannot_spoof_verified_status(monkeypatch):
    from src.services import screening_service

    uid = str(uuid4())
    replies = iter([{"forwarded_to_manager": True, "forwarded_to_user_id": uid, "recruiter_status": "PENDING"},
                    {"role": "HIRING_MANAGER"}, {"created_at": datetime.now(UTC)}])
    monkeypatch.setattr(screening_service, "one", lambda *args: next(replies))
    writer = MagicMock()
    monkeypatch.setattr(screening_service, "execute", writer)
    payload = ManagerDecisionRequest(decision="REJECTED", rejection_reasons=[dict(reason(), evidence_verified=True, source_cv_id=str(uuid4()))])
    screening_service.submit_manager_decision(str(uuid4()), payload, object(), uid)
    saved = writer.call_args.args[2][-2].adapted[0]
    assert saved["evidence_verified"] is False
    assert saved["source_cv_id"] is None


def test_hm_rejection_for_required_skill_flags_candidate():
    """Khi HM điền lý do từ chối là thiếu Kỹ năng bắt buộc, quét CV thiếu tiêu chí đó sẽ gắn cờ."""
    summary = service.aggregate_decisions([
        decision(rejection_reasons=[
            reason("Kỹ năng bắt buộc: React", "SKILL_GAP"),
            reason("Docker", "SKILL_GAP"),
        ])
    ])
    job_info = {"guidelines": summary["guidelines_by_job"]["job-1"]}
    # CV thiếu React (dù có tiền tố hay không) đều được gắn cờ cảnh báo
    result_react = service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["React"])
    assert result_react["has_rejection_risk"] is True
    assert "Kỹ năng bắt buộc: React" in result_react["matched_risk_factors"]
    assert result_react["score_risk"] is False  # Không tự động trừ điểm hay loại luôn

    # CV thiếu Docker với prefix 'Kỹ năng bắt buộc: Docker'
    result_docker = service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["Thiếu kỹ năng bắt buộc: Docker"])
    assert result_docker["has_rejection_risk"] is True
    assert "Docker" in result_docker["matched_risk_factors"]

    # CV không thiếu tiêu chí bị từ chối thì không gắn cờ
    result_clean = service.evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=["Python", "Vue"])
    assert result_clean["has_rejection_risk"] is False
    assert result_clean["matched_risk_factors"] == []


@pytest.mark.parametrize("outcome,review,stale,expected", [
    ("MISSING", None, False, True),
    ("MATCHED", "rejected", False, True),
    ("MISSING", "accepted", False, False),
    ("MISSING", None, True, False),
])
@pytest.mark.parametrize("grouped", [False, True])
@pytest.mark.parametrize("engine_upgrade", [False, True])
def test_get_screening_detail_marks_hm_rejection_risk_on_criterion(monkeypatch, outcome, review, stale, expected, grouped, engine_upgrade):
    if stale and engine_upgrade:
        expected = True
    import src.services.manager_decision_insights_service as insights_mod
    from src.services import screening_service

    app_id = str(uuid4())
    run_id = str(uuid4())
    job_id = str(uuid4())
    user_id = str(uuid4())

    def mock_one(conn, query, params, err=None):
        if "FROM job_applications" in query:
            return {
                "id": app_id,
                "job_id": job_id,
                "full_name": "Test Candidate",
                "email": "cand@test.com",
                "title": "Software Engineer",
                "recruiter_status": "REVIEW",
                "manager_decision": None,
                "manager_notes": None,
                "manager_reviewed_at": None,
                "manager_reviewer_name": None,
                "forwarded_to_manager": False,
                "forwarded_to_user_id": None,
                "forwarded_at": None,
                "forwarding_notes": None,
                "recipient_name": None,
                "sender_name": None,
                "sender_email": None,
            }
        if "FROM structured_cv" in query:
            return {"extracted_text": "Sample CV"}
        if "FROM jds" in query:
            return {"content": "Sample JD"}
        return {}

    monkeypatch.setattr(screening_service, "one", mock_one)

    fake_run = {
        "id": run_id,
        "scoring_version": "v2",
        "scoring_config": {},
        "fit_score": 85.0,
        "explanation": {"skill_assessments": [
            {"requirement": "React", "matched": False, "required": True},
            {"requirement": "Python", "matched": True, "required": True},
        ]} if grouped else {},
        "structured_cv_id": str(uuid4()),
        "jd_id": str(uuid4()),
    }

    fake_criteria = [
        {
            "id": str(uuid4()),
            "description": "Kỹ năng bắt buộc" if grouped else "Kỹ năng React",
            "category": "SKILL",
            "outcome": outcome,
            "weight": 0.5,
            "score": 0.0,
            "evidence": [],
            "explanation": "Ứng viên không có kinh nghiệm React",
        },
        {
            "id": str(uuid4()),
            "description": "Kỹ năng Python",
            "category": "SKILL",
            "outcome": "MATCHED",
            "weight": 0.5,
            "score": 100.0,
            "evidence": [{"quote": "5 years Python"}],
            "explanation": "Có kinh nghiệm",
        },
    ]

    monkeypatch.setattr(screening_service, "latest_run", lambda app_id, conn: fake_run)
    monkeypatch.setattr(screening_service, "screening_is_stale", lambda run, conn, **kwargs:
                        stale and not (kwargs.get("evidence_only") and engine_upgrade))
    monkeypatch.setattr(screening_service, "adjustments", lambda run_id, conn: [
        {"criterion_result_id": fake_criteria[0]["id"], "review": review, "note": "Test review"},
    ] if review else [])

    def mock_rows(conn, query, params):
        if "FROM criterion_results" in query:
            return fake_criteria
        if "FROM application_interviews" in query:
            return []
        if "FROM skill_assessments" in query:
            return []
        return []

    monkeypatch.setattr(screening_service, "rows", mock_rows)

    hm_guidelines = {
        "matched_by": "job",
        "guidelines": {
            "rejected_count": 2,
            "confirmed_reasons": [
                {"subject": "Kỹ năng bắt buộc: React", "category": "SKILL_GAP", "count": 2}
            ],
            "risk_factors": ["Kỹ năng bắt buộc: React"],
            "top_rejection_reasons": ["Kỹ năng bắt buộc: React"],
        },
    }
    monkeypatch.setattr(
        insights_mod,
        "get_guidelines_for_job",
        lambda **kwargs: hm_guidelines,
    )

    current_user = {"id": user_id, "role": "RECRUITER"}
    detail = screening_service.get_screening_detail(app_id, object(), current_user=current_user)

    # Candidate has risk flag
    assert detail["hm_rejection_risk"]["has_rejection_risk"] is expected
    # Fit score is NOT reduced or auto-rejected
    assert detail["fit_score"] == 85.0
    assert detail["adjusted_score"] == (79.0 if review == "rejected" else 85.0)

    # Criteria flags: React is flagged, Python is not
    criteria_by_label = {c["label"]: c for c in detail["criteria"]}
    assert criteria_by_label["Kỹ năng bắt buộc" if grouped else "Kỹ năng React"]["is_hm_rejection_risk"] is expected
    assert criteria_by_label["Kỹ năng Python"]["is_hm_rejection_risk"] is False


@pytest.mark.parametrize("stale,evidence_stale", [(False, False), (True, True), (True, False)])
@pytest.mark.parametrize("grouped", [False, True])
def test_list_applications_for_job_flags_hm_rejection_risk_without_auto_reject(monkeypatch, stale, evidence_stale, grouped):
    import src.services.manager_decision_insights_service as insights_mod
    from src.services import screening_service

    app_id = str(uuid4())
    job_id = str(uuid4())
    user_id = str(uuid4())

    fake_items = [
        {
            "application_id": app_id,
            "job_id": job_id,
            "fit_score": 92.0,
            "rejected_reviews": 0,
            "interview_status": None,
            "interview_score": None,
            "recruiter_status": "REVIEW",
            "candidate_gaps": ["Kỹ năng bắt buộc" if grouped else "Thiếu Kỹ năng bắt buộc: React"],
            "gap_criteria": [{"label": "Kỹ năng bắt buộc", "category": "SKILLS", "state": "warn"}] if grouped else [],
            "screening_analysis": {"skill_assessments": [
                {"requirement": "React", "matched": False, "required": True},
            ]} if grouped else {},
            "screening_stale": stale,
            "hm_evidence_stale": evidence_stale,
        }
    ]

    monkeypatch.setattr(screening_service, "one", lambda *args, **kwargs: {"id": job_id})
    monkeypatch.setattr(screening_service, "rows", lambda conn, query, params: list(fake_items))

    hm_guidelines = {
        "matched_by": "job",
        "guidelines": {
            "rejected_count": 3,
            "confirmed_reasons": [
                {"subject": "Kỹ năng bắt buộc: React", "category": "SKILL_GAP", "count": 3}
            ],
            "risk_factors": ["Kỹ năng bắt buộc: React"],
            "top_rejection_reasons": ["Kỹ năng bắt buộc: React"],
        },
    }
    monkeypatch.setattr(
        insights_mod,
        "get_guidelines_for_job",
        lambda **kwargs: hm_guidelines,
    )

    current_user = {"id": user_id, "role": "RECRUITER"}
    results = screening_service.list_applications_for_job(job_id, conn=object(), current_user=current_user)

    assert len(results) == 1
    res = results[0]
    # Check warning flags
    assert res["has_hm_rejection_risk"] is (not evidence_stale)
    assert res["hm_risk_factors"] == ([] if evidence_stale else ["Kỹ năng bắt buộc: React"])
    assert (res["hm_risk_message"] is not None) is (not evidence_stale)

    # CRITICAL: Verify candidate is NOT auto-rejected and fit score is preserved
    assert res["recruiter_status"] == "REVIEW"
    assert res["fit_score"] == 92.0
    assert res["adjusted_score"] == 92.0
@pytest.mark.parametrize("subject,gap", [("React", "React Native"), ("React Native", "React"), ("Java", "JavaScript")])
def test_related_skill_names_do_not_invent_hm_rejection_precedent(subject, gap):
    summary = service.aggregate_decisions([decision(rejection_reasons=[reason(subject)])])
    result = service.evaluate_candidate_against_hm_history(
        job_info={"guidelines": summary["guidelines_by_job"]["job-1"]}, candidate_gaps=[gap],
    )
    assert result["has_rejection_risk"] is False


@pytest.mark.parametrize("matched,review,expected", [
    (False, None, True), (True, None, False), (False, "accepted", False),
])
def test_java_hm_reason_matches_missing_skill_inside_group(matched, review, expected):
    from src.services.screening_service import hm_gaps_for_criterion, hm_warning_labels

    summary = service.aggregate_decisions([decision(rejection_reasons=[reason("Java")])])
    gaps = hm_gaps_for_criterion(
        {"label": "Kỹ năng bắt buộc", "category": "SKILLS", "state": "warn", "recruiter_review": review},
        [{"requirement": "Java", "matched": matched, "required": True},
         {"requirement": "JavaScript", "matched": False, "required": True}],
    )
    risk = service.evaluate_candidate_against_hm_history(
        job_info={"guidelines": summary["guidelines_by_job"]["job-1"]}, candidate_gaps=gaps,
    )
    assert risk["has_rejection_risk"] is expected
    assert risk["matched_risk_factors"] == (["Java"] if expected else [])
    labels = hm_warning_labels(
        [{"label": "Kỹ năng bắt buộc", "category": "SKILLS", "state": "warn", "recruiter_review": review}],
        [{"requirement": "Java", "matched": matched, "required": True}], risk["matched_risk_factors"],
    )
    assert labels == (["Thiếu kỹ năng bắt buộc: Java"] if expected else [])


@pytest.mark.parametrize("status", ["SHORTLIST", "REJECT", "PENDING"])
@pytest.mark.parametrize("note", [None, "", "   ", "HR note"])
def test_hr_decisions_allow_optional_notes_without_fabricating_reasons(monkeypatch, status, note):
    from src.models.schemas import RecruiterDecisionRequest
    from src.services import screening_service

    payload = RecruiterDecisionRequest(status=status, **({"reason": note} if note is not None else {}))
    calls = []

    def one(conn, query, params, *args):
        calls.append((query, params))
        return {"recruiter_status": "REVIEW"} if query.startswith("SELECT") else {"created_at": datetime.now(UTC)}

    monkeypatch.setattr(screening_service, "one", one)
    monkeypatch.setattr(screening_service, "execute", lambda *args: None)
    result = screening_service.update_application_decision("app-1", payload, object(), "hr-1")
    assert result["reason"] == (note or "").strip()
    assert calls[-1][1][4] == (note or "").strip()


def test_hm_rejection_for_required_skill_group_matches_missing_required_skill():
    summary = service.aggregate_decisions([decision(rejection_reasons=[reason("Kỹ năng bắt buộc")])])
    risk = service.evaluate_candidate_against_hm_history(
        job_info={"guidelines": summary["guidelines_by_job"]["job-1"]},
        candidate_gaps=["Kỹ năng bắt buộc", "Java"],
    )
    assert risk["has_rejection_risk"] is True
    assert "Kỹ năng bắt buộc" in risk["matched_risk_factors"]
    assert "Kỹ năng bắt buộc" in risk["hr_warning_message"]
