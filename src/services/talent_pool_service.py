from fastapi import HTTPException

from src.models.schemas import (
    ReapplicationImprovement,
    ReapplicationInsightResponse,
    TalentPoolCandidateResponse,
)
from src.services.mock_store import mock_store


def list_talent_pool(search_query: str | None = None) -> list[TalentPoolCandidateResponse]:
    """Lấy danh sách các ứng viên trong Kho tài năng (Talent Pool) từ các đợt tuyển trước."""
    pool = mock_store.talent_pool

    if search_query:
        q = search_query.strip().lower()
        pool = [
            p for p in pool
            if q in p["name"].lower() or q in p["email"].lower() or q in p["skills"].lower()
        ]

    results = []
    for p in pool:
        improvements = [
            ReapplicationImprovement(
                title=imp["title"],
                before=imp["before"],
                after=imp["after"],
                impact=imp["impact"],
            )
            for imp in p.get("improvements", [])
        ]
        results.append(
            TalentPoolCandidateResponse(
                id=p["id"],
                name=p["name"],
                email=p["email"],
                skills=p["skills"],
                previous_role=p.get("previous_role"),
                last_applied=p.get("last_applied"),
                outcome=p.get("outcome"),
                reapplied=p.get("reapplied", False),
                current_application=p.get("current_application"),
                ai_match=p.get("ai_match", 0),
                backend_match=p.get("backend_match", 0),
                gaps=p.get("gaps", []),
                improvements=improvements,
            )
        )
    return results


def get_reapplication_insight(candidate_id: str) -> ReapplicationInsightResponse:
    """Lấy thông tin so sánh và cải thiện năng lực của ứng viên khi nộp lại cho vị trí mới."""
    target = None
    for p in mock_store.talent_pool:
        if p["id"] == candidate_id or str(p.get("candidate_id")) == candidate_id:
            target = p
            break

    if not target:
        raise HTTPException(status_code=404, detail="Candidate not found in talent pool")

    improvements = [
        ReapplicationImprovement(
            title=imp["title"],
            before=imp["before"],
            after=imp["after"],
            impact=imp["impact"],
        )
        for imp in target.get("improvements", [])
    ]

    return ReapplicationInsightResponse(
        candidate_id=target["id"],
        name=target["name"],
        email=target["email"],
        current_job_title=target.get("current_application", "AI / LLM Engineer"),
        previous_role=target.get("previous_role"),
        last_applied=target.get("last_applied"),
        improvements=improvements,
        gaps=target.get("gaps", []),
        ai_match_score=target.get("ai_match", 0),
    )
