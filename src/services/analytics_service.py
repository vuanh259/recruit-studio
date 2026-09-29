from collections import Counter
from uuid import UUID

from fastapi import HTTPException

from src.models.schemas import (
    CampaignAnalyticsResponse,
    CampaignFunnelResponse,
    RejectionReasonBreakdown,
)
from src.services.mock_store import mock_store


def get_campaign_analytics(job_id: UUID, conn=None) -> CampaignAnalyticsResponse:
    """Lấy dữ liệu phễu tuyển dụng và phân tích lý do từ chối theo campaign."""
    job = mock_store.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    apps = [a for a in mock_store.applications.values() if a["job_id"] == job_id]
    total_apps = len(apps)

    screened_count = len([a for a in apps if a["recruiter_status"] != "PENDING"])
    approved_count = len([a for a in apps if a["recruiter_status"] in ("SHORTLIST", "HIRED")])

    interviewed_count = 0
    offer_ready_count = 0

    for a in apps:
        app_id = a["application_id"]
        evals = mock_store.interview_evaluations.get(app_id, [])
        scored = [e["score"] for e in evals if e.get("score") is not None]
        if scored:
            interviewed_count += 1
            avg = sum(scored) / len(scored)
            if avg >= 4.0:
                offer_ready_count += 1

    funnel = CampaignFunnelResponse(
        job_id=job_id,
        job_title=job["title"],
        total_applications=total_apps,
        screened_count=screened_count,
        approved_count=approved_count,
        interviewed_count=interviewed_count,
        offer_ready_count=offer_ready_count,
    )

    # Thống kê lý do từ chối
    rejection_reasons = []
    rejected_events = [
        event for event in mock_store.status_history
        if event.get("new_status") == "REJECT" and event.get("reason_category")
    ]

    if rejected_events:
        counts = Counter(e["reason_category"] for e in rejected_events)
        total_rej = len(rejected_events)
        for cat, cnt in counts.most_common():
            rejection_reasons.append(
                RejectionReasonBreakdown(
                    category=cat,
                    count=cnt,
                    percentage=round((cnt / total_rej) * 100, 1),
                )
            )
    else:
        # Default mock breakdown for demonstration
        rejection_reasons = [
            RejectionReasonBreakdown(category="PRODUCTION_CLOUD", count=3, percentage=50.0),
            RejectionReasonBreakdown(category="RAG_LLM", count=2, percentage=33.3),
            RejectionReasonBreakdown(category="EXPERIENCE_GAP", count=1, percentage=16.7),
        ]

    return CampaignAnalyticsResponse(
        job_id=job_id,
        job_title=job["title"],
        funnel=funnel,
        rejection_reasons=rejection_reasons,
    )
