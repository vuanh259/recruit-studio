"""Exercise real service, access and SQL view contracts; no AI or production workers."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from starlette.requests import Request

from benchmark.workflow_database import workflow_state
from src.core.access import authorize_resource
from src.core.auth import get_hr
from src.models.schemas import ForwardToManagerRequest, InterviewScoreSubmit, ManagerDecisionRequest
from src.services import interview_service, screening_service
from src.services.db_utils import one, rows


def authorize(conn: Any, application: str, actor: dict) -> None:
    """Run the production resource dependency with trusted fixture identity, not fake auth success."""
    scope = {"type": "http", "method": "POST", "scheme": "http", "server": ("benchmark.invalid", 80),
             "path": f"/api/v1/applications/{application}/manager-decision", "headers": [],
             "query_string": b"", "path_params": {"application_id": application}}
    authorize_resource(Request(scope), user=actor, conn=conn)


def score_authorize(conn: Any, evaluation: str, actor: dict) -> None:
    """Apply real recruiter role and application ownership checks before a score write."""
    scope = {"type": "http", "method": "PUT", "scheme": "http", "server": ("benchmark.invalid", 80),
             "path": f"/api/v1/interviews/{evaluation}/score", "headers": [],
             "query_string": b"", "path_params": {"evaluation_id": evaluation}}
    authorize_resource(Request(scope), user=actor, conn=conn)
    get_hr(user=actor)


def pg_average(values: list[int]) -> float:
    """Independent oracle follows numeric half-up rounding, not Python bankers' rounding."""
    value = sum(Decimal(item) for item in values) / len(values) if values else Decimal(0)
    return float(value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


def expected_scorecard(scores: list[int | None]) -> dict:
    """The product view is an unweighted 1–5 mean, not the JD matching weighted score."""
    answered = [score for score in scores if score is not None]
    return {"total_questions": 3, "answered_questions": len(answered), "total_score": sum(answered),
            "average_score": pg_average(answered),
            **{f"level{index}_average": float(score or 0) for index, score in enumerate(scores, 1)}}


def score_profile(conn: Any, application: str, inputs: tuple) -> dict:
    """Save actual interview scores, compare their view, and retain answer context for human review."""
    scores, context, users = inputs
    before = interview_service.get_interview_questions(application, conn)
    evidence = []
    status = 200
    for item, question, score in zip(before, context["questions"], scores, strict=True):
        if score is None:
            continue
        answer = question["answers"].get(str(score), "Invalid numeric boundary control; not a real answer.")
        try:
            payload = interview_payload(question, score, answer)
            score_authorize(conn, str(item["id"]), users["recruiter"])
            interview_service.submit_interview_score(item["id"], payload, conn, users["recruiter"]["id"])
        except ValidationError:
            status = 422
            break
        evidence.append(interview_evidence(question, score, answer))
    saved = interview_service.get_interview_questions(application, conn)
    actual = interview_service.get_scorecard_summary(application, conn)
    valid = all(score is None or 1 <= score <= 5 for score in scores)
    expected = expected_scorecard(scores if valid else [None, None, None])
    checks = compare_scorecard(conn, application, (actual, expected))
    checks["status"] = status == (200 if valid else 422)
    checks["scores_saved"] = [item["score"] for item in saved] == (scores if valid else [None, None, None])
    checks["preserved_questions"] = [item["question"] for item in before] == [item["question"] for item in saved]
    checks.update(saved_score_checks(saved, evidence, users))
    checks.update(score_permission_checks(conn, saved[0], users))
    return {"actual_status": status, "expected_status": 200 if valid else 422, "checks": checks,
            "scorecard": {key: float(actual[key]) for key in expected}, "expected_scorecard": expected, "evidence": evidence}


def interview_payload(question: dict, score: int, answer: str) -> InterviewScoreSubmit:
    """Use only separately authored evidence in the reviewed reference, never infer it from a number."""
    return InterviewScoreSubmit(score=score, notes=score_notes(question, score, answer),
                                evaluation_evidence=question.get('score_evidence', {}).get(str(score)))


def compare_scorecard(conn: Any, application: str, summaries: tuple) -> dict:
    """Compare real SQL aggregation and the campaign's existing >=4 offer-ready threshold."""
    actual, expected = summaries
    checks = {key: float(actual[key]) == value for key, value in expected.items()}
    campaign = one(conn, "SELECT f.offer_ready_count FROM campaign_funnel_metrics f "
                   "JOIN job_applications a ON a.job_id=f.job_id WHERE a.id=%s", (application,))
    checks["offer_ready_threshold"] = campaign["offer_ready_count"] == int(
        expected["answered_questions"] > 0 and expected["average_score"] >= 4)
    return checks


def interview_evidence(question: dict, score: int, answer: str) -> dict:
    """Retain the scored answer and comment so humans can assess more than arithmetic."""
    return {"question": question["question"], "criterion": question["criterion"],
            "answer": answer, "score": score,
            "comment": question.get("recruiter_comments", {}).get(str(score), answer),
            "notes": score_notes(question, score, answer)}


def score_notes(question: dict, score: int, answer: str) -> str:
    """New fixtures separate observed answer and recruiter draft comment; legacy notes stay unchanged."""
    comment = question.get("recruiter_comments", {}).get(str(score))
    return f"Câu trả lời giả lập: {answer}\nNhận xét recruiter (nháp): {comment}" if comment else answer


def saved_score_checks(saved: list[dict], evidence: list[dict], users: dict) -> dict:
    """Persist both evidence notes and the exact interviewer identity, not just a mean score."""
    scored = [item for item in saved if item["score"] is not None]
    return {"attribution": all(str(item["interviewer_id"]) == users["recruiter"]["id"] for item in scored),
            "notes_saved": [item["notes"] for item in scored] == [item.get("notes", item["answer"]) for item in evidence]}


def score_permission_checks(conn: Any, question: dict, users: dict) -> dict:
    """Try unauthorized score writes, then roll back each control without corrupting the assessed scorecard."""
    checks = {}
    for name, expected_status in (("other_recruiter", 404), ("manager", 403)):
        with conn.cursor() as cur:
            cur.execute("SAVEPOINT permission_control")
        try:
            score_authorize(conn, str(question["id"]), users[name])
            interview_service.submit_interview_score(question["id"], InterviewScoreSubmit(score=2, notes="Unauthorized control"),
                                                       conn, users[name]["id"])
            checks[name + "_denied"] = False
        except HTTPException as exc:
            checks[name + "_denied"] = exc.status_code == expected_status
        finally:
            saved = one(conn, "SELECT score,notes,interviewer_id FROM interview_evaluations WHERE id=%s", (str(question["id"]),))
            checks[name + "_no_mutation"] = all(saved[key] == question[key] for key in saved)
            with conn.cursor() as cur:
                cur.execute("ROLLBACK TO SAVEPOINT permission_control")
                cur.execute("RELEASE SAVEPOINT permission_control")
    return checks


def manager_payload(profile: dict, name: str) -> ManagerDecisionRequest:
    """Validate the same request schema as the endpoint; do not simulate its verdict."""
    reasons = []
    if name in {"unconfirmed_reason", "legacy_reason"}:
        reasons = [{"category": "SKILL_GAP", "subject": "Interview observation", "evidence": "No concrete verification steps.",
                    "evidence_source": "LEGACY" if name == "legacy_reason" else "INTERVIEW",
                    "confirmed": name == "legacy_reason"}]
    return ManagerDecisionRequest(decision=profile["decision"], notes=profile["notes"], rejection_reasons=reasons,
                                  rationale=profile.get('rationale'))


def feedback_checks(conn: Any, application: str, users: dict) -> dict:
    """Check recipient scoping and read idempotency against real persisted feedback rows."""
    notification = one(conn, "SELECT id,recipient_id FROM manager_feedback_notifications WHERE application_id=%s LIMIT 1",
                       (application,))
    recipient = str(notification["recipient_id"])
    first = screening_service.mark_manager_feedback_read(application, notification["id"], conn, recipient)
    second = screening_service.mark_manager_feedback_read(application, notification["id"], conn, recipient)
    denied = False
    try:
        screening_service.mark_manager_feedback_read(application, notification["id"], conn, users["other_recruiter"]["id"])
    except HTTPException as exc:
        denied = exc.status_code == 404
    return {"feedback_idempotent": first["read_at"] is not None and first["read_at"] == second["read_at"],
            "feedback_recipient_scope": denied}


def manager_profile(conn: Any, application: str, inputs: tuple) -> dict:
    """Run actual forwarding, authorization, decision, audit and notification contracts."""
    name, profile, users = inputs
    if profile["forwarded"]:
        screening_service.forward_application_to_manager(application, ForwardToManagerRequest(notes="Benchmark delivery"),
                                                           conn, users["recruiter"]["id"])
    before = workflow_state(conn, application)
    status, response = manager_attempt(conn, application, (name, profile, users[profile['actor']]))
    after = workflow_state(conn, application)
    checks = {"status": status == profile["expected_status"]}
    checks["delivery"] = before["deliveries"] == int(profile["forwarded"]) and before["forwarded_to_manager"] == profile["forwarded"]
    if status == 200:
        checks.update(manager_success_checks(conn, application, (profile, users, before, after)))
    else:
        checks["no_unauthorized_mutation"] = before == after
    return {"actual_status": status, "expected_status": profile["expected_status"], "checks": checks,
            "before": before, "after": after, "profile": profile, 'evidence_warnings': response.get('evidence_warnings')}


def manager_attempt(conn: Any, application: str, inputs: tuple) -> tuple:
    """Observe the real service warnings without inventing expectations from its output."""
    name, profile, actor = inputs
    try:
        authorize(conn, application, actor)
        resolved = linked_manager_profile(conn, application, profile)
        return 200, screening_service.submit_manager_decision(application, manager_payload(resolved, name), conn, actor['id'])
    except HTTPException as exc:
        return exc.status_code, {}
    except ValidationError:
        return 422, {}


def linked_manager_profile(conn: Any, application: str, profile: dict) -> dict:
    """Bind a reviewed interview level to its runtime ID; never hardcode IDs or invent quotes."""
    rationale = profile.get('rationale')
    if not rationale or rationale.get('evidence_source') != 'INTERVIEW':
        return profile
    question = one(conn, 'SELECT id FROM interview_evaluations WHERE application_id=%s AND level=%s '
                   'AND question_index=0 AND score IS NOT NULL',
                   (application, profile.get('interview_level')), 'Referenced scored interview not found')
    return {**profile, 'rationale': {**rationale, 'interview_id': str(question['id'])}}


def manager_success_checks(conn: Any, application: str, inputs: tuple) -> dict:
    """Expected status/audit recipients are independent of the service's return dictionary."""
    profile, users, before, after = inputs
    decision = profile["decision"]
    final = decision != "PENDING"
    expected_status = {"ACCEPTED": "SHORTLIST", "REJECTED": "REJECT", "PENDING": before["recruiter_status"]}[decision]
    recipients = {users[name]["id"] for name in ("admin", "recruiter")} - {users[profile["actor"]]["id"]} if final else set()
    actual = rows(conn, "SELECT recipient_id FROM manager_feedback_notifications WHERE application_id=%s", (application,))
    checks = {"decision": after["manager_decision"] == decision, "recruiter_status": after["recruiter_status"] == expected_status,
              "audit_count": after["history"] == before["history"] + 1,
              "notification_recipients": {str(item["recipient_id"]) for item in actual} == recipients,
              "notes_saved": after["manager_notes"] == (profile["notes"].strip() or (profile.get('rationale') or {}).get('assessment') or None)}
    event = one(conn, "SELECT actor_id,new_status,reason FROM application_status_history WHERE application_id=%s "
                "AND reason LIKE 'Hiring Manager quyết định:%%' "
                "ORDER BY created_at DESC,id DESC LIMIT 1", (application,))
    checks["audit_content"] = str(event["actor_id"]) == users[profile["actor"]]["id"] and event["new_status"] == expected_status and decision in event["reason"]
    if recipients and actual:
        checks.update(feedback_checks(conn, application, users))
    return checks
