from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException

from src.models.schemas import (
    InterviewEvaluationResponse,
    InterviewScoreSubmit,
    ScorecardSummaryResponse,
)
from src.services.mock_store import mock_store


def get_interview_questions(application_id: UUID, conn=None) -> list[InterviewEvaluationResponse]:
    """Lấy danh sách câu hỏi phỏng vấn theo 3 mức độ (Level 1, 2, 3) cho ứng viên."""
    app = mock_store.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    questions = mock_store.interview_evaluations.get(application_id, [])
    # Sắp xếp theo level, question_index
    questions.sort(key=lambda x: (x["level"], x["question_index"]))

    return [
        InterviewEvaluationResponse(
            id=q["id"],
            application_id=q["application_id"],
            interviewer_id=q.get("interviewer_id"),
            level=q["level"],
            question_index=q["question_index"],
            criterion=q["criterion"],
            question=q["question"],
            variant_version=q.get("variant_version", 0),
            priority=q.get("priority"),
            reason=q.get("reason"),
            score=q.get("score"),
            notes=q.get("notes"),
            created_at=q["created_at"],
            updated_at=q["updated_at"],
        )
        for q in questions
    ]


def generate_interview_questions(application_id: UUID, conn=None) -> list[InterviewEvaluationResponse]:
    """Sinh bộ câu hỏi phỏng vấn 3 mức độ dựa trên kỹ năng và gaps của ứng viên."""
    app = mock_store.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    gaps = app.get("gaps", ["Kinh nghiệm thực chiến"])
    gap_main = gaps[0] if gaps else "Kỹ năng chuyên môn"

    now = datetime.now(UTC)
    new_questions = [
        {
            "id": uuid4(),
            "application_id": application_id,
            "interviewer_id": None,
            "level": 1,
            "question_index": 0,
            "criterion": "Nền tảng kỹ thuật cốt lõi",
            "question": "Anh/chị hãy giải thích nguyên lý hoạt động của cơ chế Attention và cách tinh chỉnh siêu tham số trong PyTorch?",
            "variant_version": 0,
            "priority": "Cao",
            "reason": "Đánh giá kiến thức nền tảng vững chắc",
            "score": None,
            "notes": None,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": uuid4(),
            "application_id": application_id,
            "interviewer_id": None,
            "level": 2,
            "question_index": 0,
            "criterion": f"Xác minh: {gap_main}",
            "question": f"Anh/chị giải quyết bài toán {gap_main} như thế nào trong môi trường production thực tế?",
            "variant_version": 0,
            "priority": "Cao",
            "reason": f"Làm rõ điểm còn thiếu trong hồ sơ: {gap_main}",
            "score": None,
            "notes": None,
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": uuid4(),
            "application_id": application_id,
            "interviewer_id": None,
            "level": 3,
            "question_index": 0,
            "criterion": "Thiết kế kiến trúc & Tối ưu chịu tải",
            "question": "Khi hệ thống RAG cần phục vụ hàng triệu truy vấn với độ trễ dưới 200ms, anh/chị thiết kế tầng cache và vector index ra sao?",
            "variant_version": 0,
            "priority": "Trung bình",
            "reason": "Kiểm tra tư duy kiến trúc và quy mô lớn",
            "score": None,
            "notes": None,
            "created_at": now,
            "updated_at": now,
        },
    ]

    mock_store.interview_evaluations[application_id] = new_questions
    return get_interview_questions(application_id, conn)


def regenerate_question_variant(evaluation_id: UUID, conn=None) -> InterviewEvaluationResponse:
    """Tạo biến thể câu hỏi khác (Regenerate variant) khi recruiter muốn đổi câu hỏi."""
    target_q = None

    for app_id, questions in mock_store.interview_evaluations.items():
        for q in questions:
            if q["id"] == evaluation_id:
                target_q = q
                break
        if target_q:
            break

    if not target_q:
        raise HTTPException(status_code=404, detail="Interview question not found")

    target_q["variant_version"] = target_q.get("variant_version", 0) + 1
    v = target_q["variant_version"]

    variants = {
        1: [
            "Anh/chị xử lý bất đồng bộ (async/await) và memory leak trong Python như thế nào khi scale ứng dụng?",
            "Trong kiến trúc RAG, làm thế nào để anh/chị cân bằng giữa recall và precision khi trích xuất chunk?",
            "Nếu API embedding của OpenAI bị rate limit, giải pháp fallback dự phòng của anh/chị là gì?",
        ],
        2: [
            "Anh/chị đã từng áp dụng kỹ thuật Reranking (Cross-Encoder / Cohere) chưa và hiệu quả ra sao?",
            "Hãy chia sẻ một sự cố production khó nhất mà anh/chị từng gặp và cách khắc phục?",
            "Làm thế nào để giám sát (observability) độ lệch dữ liệu (data drift) của mô hình trên production?",
        ],
        3: [
            "Làm thế nào để tối ưu chi phí token và chi phí vector database khi hệ thống mở rộng?",
            "Anh/chị hãy thiết kế chiến lược Zero-Downtime Deployment cho mô hình LLM lớn?",
            "Trong kịch bản multi-tenant, anh/chị cô lập vector data và quyền truy cập như thế nào?",
        ],
    }

    level = target_q["level"]
    var_list = variants.get(level, variants[1])
    new_text = var_list[v % len(var_list)]
    target_q["question"] = f"{new_text} (Biến thể v{v})"
    target_q["updated_at"] = datetime.now(UTC)

    return InterviewEvaluationResponse(
        id=target_q["id"],
        application_id=target_q["application_id"],
        interviewer_id=target_q.get("interviewer_id"),
        level=target_q["level"],
        question_index=target_q["question_index"],
        criterion=target_q["criterion"],
        question=target_q["question"],
        variant_version=target_q["variant_version"],
        priority=target_q.get("priority"),
        reason=target_q.get("reason"),
        score=target_q.get("score"),
        notes=target_q.get("notes"),
        created_at=target_q["created_at"],
        updated_at=target_q["updated_at"],
    )


def submit_interview_score(
    evaluation_id: UUID,
    payload: InterviewScoreSubmit,
    conn=None,
) -> InterviewEvaluationResponse:
    """Chấm điểm 1–5 và cập nhật ghi chú cho câu hỏi phỏng vấn."""
    if not (1 <= payload.score <= 5):
        raise HTTPException(status_code=422, detail="Score must be between 1 and 5")

    target_q = None
    target_app_id = None

    for app_id, questions in mock_store.interview_evaluations.items():
        for q in questions:
            if q["id"] == evaluation_id:
                target_q = q
                target_app_id = app_id
                break
        if target_q:
            break

    if not target_q:
        raise HTTPException(status_code=404, detail="Interview question not found")

    target_q["score"] = payload.score
    target_q["notes"] = payload.notes
    target_q["updated_at"] = datetime.now(UTC)

    # Cập nhật interview_status cho application
    if target_app_id and target_app_id in mock_store.applications:
        app = mock_store.applications[target_app_id]
        evals = mock_store.interview_evaluations.get(target_app_id, [])
        scored = [e["score"] for e in evals if e.get("score") is not None]
        app["interview_score"] = round(sum(scored) / len(scored), 2) if scored else None
        app["interview_status"] = "completed" if len(scored) == len(evals) else "in_progress"

    return InterviewEvaluationResponse(
        id=target_q["id"],
        application_id=target_q["application_id"],
        interviewer_id=target_q.get("interviewer_id"),
        level=target_q["level"],
        question_index=target_q["question_index"],
        criterion=target_q["criterion"],
        question=target_q["question"],
        variant_version=target_q.get("variant_version", 0),
        priority=target_q.get("priority"),
        reason=target_q.get("reason"),
        score=target_q["score"],
        notes=target_q["notes"],
        created_at=target_q["created_at"],
        updated_at=target_q["updated_at"],
    )


def get_scorecard_summary(application_id: UUID, conn=None) -> ScorecardSummaryResponse:
    """Lấy tổng hợp bảng điểm phỏng vấn theo view interview_scorecards."""
    app = mock_store.applications.get(application_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    questions = mock_store.interview_evaluations.get(application_id, [])
    total_q = len(questions)
    scored_q = [q for q in questions if q.get("score") is not None]
    answered_q = len(scored_q)
    total_score = sum(q["score"] for q in scored_q)
    average_score = round(total_score / answered_q, 2) if answered_q > 0 else 0.0

    lvl1 = [q["score"] for q in scored_q if q["level"] == 1]
    lvl2 = [q["score"] for q in scored_q if q["level"] == 2]
    lvl3 = [q["score"] for q in scored_q if q["level"] == 3]

    last_eval = max([q["updated_at"] for q in scored_q], default=None)

    return ScorecardSummaryResponse(
        application_id=application_id,
        job_id=app["job_id"],
        candidate_id=app["candidate_id"],
        candidate_name=app["candidate_name"],
        job_title=app["job_title"],
        total_questions=total_q,
        answered_questions=answered_q,
        total_score=total_score,
        average_score=average_score,
        level1_average=round(sum(lvl1) / len(lvl1), 2) if lvl1 else 0.0,
        level2_average=round(sum(lvl2) / len(lvl2), 2) if lvl2 else 0.0,
        level3_average=round(sum(lvl3) / len(lvl3), 2) if lvl3 else 0.0,
        last_evaluated_at=last_eval,
    )
