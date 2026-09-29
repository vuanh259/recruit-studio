from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException

from src.models.schemas import (
    ApplicationListItemResponse,
    CriterionEvidence,
    CriterionReviewResponse,
    RecruiterDecisionRequest,
    RecruiterDecisionResponse,
    ScreeningDetailResponse,
)
from src.services.mock_store import mock_store


def list_applications_for_job(
    job_id: UUID,
    status_filter: str | None = None,
    search_query: str | None = None,
    conn=None,
) -> list[ApplicationListItemResponse]:
    """Lấy danh sách hồ sơ ứng viên nộp vào Job kèm fit score, match tier và trạng thái phỏng vấn."""
    apps = [a for a in mock_store.applications.values() if a["job_id"] == job_id]

    if status_filter and status_filter.upper() != "ALL":
        apps = [a for a in apps if a["recruiter_status"].upper() == status_filter.upper()]

    if search_query:
        query_norm = search_query.strip().lower()
        apps = [
            a
            for a in apps
            if query_norm in a["candidate_name"].lower()
            or query_norm in a["candidate_email"].lower()
            or any(query_norm in c["label"].lower() for c in a.get("criteria", []))
        ]

    # Sắp xếp theo fit_score giảm dần
    apps.sort(key=lambda x: x["fit_score"], reverse=True)

    results = []
    for app in apps:
        app_id = app["application_id"]
        # Tính điểm phỏng vấn nếu có
        evals = mock_store.interview_evaluations.get(app_id, [])
        scored_evals = [e["score"] for e in evals if e.get("score") is not None]
        avg_interview = round(sum(scored_evals) / len(scored_evals), 2) if scored_evals else None
        interview_status = "completed" if len(scored_evals) == len(evals) and evals else ("in_progress" if scored_evals else None)

        results.append(
            ApplicationListItemResponse(
                application_id=app["application_id"],
                candidate_id=app["candidate_id"],
                candidate_name=app["candidate_name"],
                candidate_email=app["candidate_email"],
                job_id=app["job_id"],
                job_title=app["job_title"],
                cv_version=app["cv_version"],
                fit_score=app["fit_score"],
                adjusted_score=app.get("adjusted_score", app["fit_score"]),
                match_tier=app["match_tier"],
                recruiter_status=app["recruiter_status"],
                drive_file_id=app.get("drive_file_id"),
                interview_status=interview_status,
                interview_score=avg_interview,
                applied_at=app["applied_at"],
            )
        )
    return results


def get_screening_detail(application_id: UUID, conn=None) -> ScreeningDetailResponse:
    """Lấy chi tiết so sánh CV vs JD, danh sách tiêu chí chấm, trích dẫn bằng chứng và đánh giá recruiter."""
    app = mock_store.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    job = mock_store.jobs.get(app["job_id"], {})
    jd_body = job.get("body", "Yêu cầu kỹ thuật tiêu chuẩn cho vị trí.")

    criteria_list = []
    app_reviews = mock_store.reviews.get(application_id, {})

    for c in app.get("criteria", []):
        rev = app_reviews.get(c["key"], {})
        criteria_list.append(
            CriterionEvidence(
                key=c["key"],
                label=c["label"],
                category=c.get("category", "skills"),
                state=c.get("state", "match"),
                weight=c.get("weight", 0.25),
                score=c.get("score", 80.0),
                quote=c.get("quote"),
                locator=c.get("locator"),
                recruiter_review=rev.get("review"),
                review_note=rev.get("note"),
            )
        )

    return ScreeningDetailResponse(
        application_id=application_id,
        candidate_name=app["candidate_name"],
        candidate_email=app["candidate_email"],
        job_title=app["job_title"],
        fit_score=app["fit_score"],
        adjusted_score=app.get("adjusted_score", app["fit_score"]),
        match_tier=app["match_tier"],
        recruiter_status=app["recruiter_status"],
        cv_text=app.get("cv_text", ""),
        jd_body=jd_body,
        criteria=criteria_list,
        gaps=app.get("gaps", []),
        strengths=app.get("strengths", []),
        history_note=app.get("history_text"),
    )


def review_criterion(
    application_id: UUID,
    criterion_key: str,
    review: str,
    note: str | None = None,
    conn=None,
) -> CriterionReviewResponse:
    """Human-in-the-loop: Recruiter duyệt ('accepted') hoặc phản bác ('rejected') tiêu chí AI gợi ý."""
    review_norm = review.strip().lower()
    if review_norm not in ("accepted", "rejected"):
        raise HTTPException(status_code=422, detail="Review status must be 'accepted' or 'rejected'")

    app = mock_store.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    if application_id not in mock_store.reviews:
        mock_store.reviews[application_id] = {}

    now = datetime.now(UTC)
    mock_store.reviews[application_id][criterion_key] = {
        "review": review_norm,
        "note": note,
        "updated_at": now,
    }

    # Tính toán lại điểm điều chỉnh (adjusted_score)
    # Theo quy tắc trong UI draft: Recruiter đánh dấu sai (-6đ cho mỗi tiêu chí bị reject)
    original_score = app["fit_score"]
    rejections_count = sum(1 for r in mock_store.reviews[application_id].values() if r["review"] == "rejected")
    adjusted = max(0.0, min(100.0, original_score - (rejections_count * 6.0)))
    app["adjusted_score"] = round(adjusted, 1)

    return CriterionReviewResponse(
        application_id=application_id,
        criterion_key=criterion_key,
        review=review_norm,
        note=note,
        original_score=original_score,
        adjusted_score=app["adjusted_score"],
        updated_at=now,
    )


def update_application_decision(
    application_id: UUID,
    payload: RecruiterDecisionRequest,
    conn=None,
) -> RecruiterDecisionResponse:
    """Recruiter ra quyết định trạng thái hồ sơ (SHORTLIST, REJECT, REVIEW, HIRED...) và ghi log lịch sử."""
    valid_statuses = {"PENDING", "REVIEW", "SHORTLIST", "REJECT", "HIRED", "WITHDRAWN"}
    new_status = payload.status.upper()
    if new_status not in valid_statuses:
        raise HTTPException(status_code=422, detail=f"Status must be one of {valid_statuses}")

    app = mock_store.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    old_status = app["recruiter_status"]
    app["recruiter_status"] = new_status
    now = datetime.now(UTC)

    # Ghi log lịch sử trạng thái kèm category cho Campaign Analytics
    mock_store.status_history.append({
        "application_id": application_id,
        "old_status": old_status,
        "new_status": new_status,
        "reason": payload.reason,
        "reason_category": payload.reason_category,
        "timestamp": now,
    })

    return RecruiterDecisionResponse(
        application_id=application_id,
        old_status=old_status,
        new_status=new_status,
        reason=payload.reason,
        reason_category=payload.reason_category,
        updated_at=now,
    )
