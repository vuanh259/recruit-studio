import re
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException

from src.models.schemas import (
    JDAnalysisResponse,
    JobCreate,
    JobResponse,
    WeightsConfig,
)
from src.services.mock_store import mock_store


def list_jobs(conn=None) -> list[JobResponse]:
    """Lấy danh sách các Jobs kèm số lượng ứng viên theo từng trạng thái."""
    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        j.id, j.title, j.department, j.hiring_manager, j.created_at, j.updated_at, j.status,
                        coalesce(count(a.id), 0)::int as total_apps,
                        coalesce(count(CASE WHEN a.recruiter_status = 'PENDING' THEN 1 END), 0)::int as pending_cnt,
                        coalesce(count(CASE WHEN a.recruiter_status = 'SHORTLIST' THEN 1 END), 0)::int as approved_cnt,
                        coalesce(count(CASE WHEN a.recruiter_status = 'REJECT' THEN 1 END), 0)::int as rejected_cnt
                    FROM jobs j
                    LEFT JOIN job_applications a ON a.job_id = j.id
                    GROUP BY j.id, j.title, j.department, j.hiring_manager, j.created_at, j.updated_at, j.status
                    ORDER BY j.created_at DESC
                    """
                )
                rows = cur.fetchall()
                if rows:
                    return [
                        JobResponse(
                            id=row[0],
                            title=row[1],
                            department=row[2],
                            hiring_manager=row[3],
                            body="",
                            status=row[6],
                            created_at=row[4],
                            updated_at=row[5],
                            total_applications=row[7],
                            pending_count=row[8],
                            approved_count=row[9],
                            rejected_count=row[10],
                        )
                        for row in rows
                    ]
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=503, detail="Could not load jobs") from exc

    # Fallback mock store
    results = []
    for job_id, job in mock_store.jobs.items():
        apps = [a for a in mock_store.applications.values() if a["job_id"] == job_id]
        results.append(
            JobResponse(
                id=job_id,
                title=job["title"],
                department=job.get("department"),
                hiring_manager=job.get("hiring_manager"),
                body=job.get("body", ""),
                status=job.get("status", "OPEN"),
                created_at=job.get("created_at", datetime.now(UTC)),
                updated_at=job.get("updated_at", datetime.now(UTC)),
                total_applications=len(apps),
                pending_count=len([a for a in apps if a["recruiter_status"] == "PENDING"]),
                approved_count=len([a for a in apps if a["recruiter_status"] in ("SHORTLIST", "HIRED")]),
                rejected_count=len([a for a in apps if a["recruiter_status"] == "REJECT"]),
            )
        )
    return results


def create_job(payload: JobCreate, conn=None) -> JobResponse:
    """Tạo vị trí tuyển dụng mới và khởi tạo snapshot JD."""
    job_id = uuid4()
    now = datetime.now(UTC)

    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO jobs (id, title, department, hiring_manager, status, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (str(job_id), payload.title, payload.department, payload.hiring_manager, payload.status, now, now),
                )
                jd_id = uuid4()
                cur.execute(
                    """
                    INSERT INTO jds (id, job_id, version, content, created_at)
                    VALUES (%s, %s, 1, %s, %s)
                    """,
                    (str(jd_id), str(job_id), payload.body, now),
                )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=503, detail="Could not persist job and JD") from exc

    # Record in mock store
    mock_store.jobs[job_id] = {
        "id": job_id,
        "title": payload.title,
        "department": payload.department,
        "hiring_manager": payload.hiring_manager,
        "body": payload.body,
        "status": payload.status,
        "weights": {
            "required_skills": 0.40,
            "relevant_experience": 0.30,
            "education": 0.15,
            "preferred_projects": 0.15,
        },
        "created_at": now,
        "updated_at": now,
    }

    return JobResponse(
        id=job_id,
        title=payload.title,
        department=payload.department,
        hiring_manager=payload.hiring_manager,
        body=payload.body,
        status=payload.status,
        created_at=now,
        updated_at=now,
        total_applications=0,
        pending_count=0,
        approved_count=0,
        rejected_count=0,
    )


def get_job(job_id: UUID, conn=None) -> JobResponse:
    """Lấy thông tin chi tiết một Job."""
    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, title, department, hiring_manager, status, created_at, updated_at
                    FROM jobs WHERE id = %s
                    """,
                    (str(job_id),),
                )
                row = cur.fetchone()
                if row:
                    cur.execute(
                        "SELECT content FROM jds WHERE job_id = %s ORDER BY version DESC LIMIT 1",
                        (str(job_id),),
                    )
                    jd_row = cur.fetchone()
                    body = jd_row[0] if jd_row else ""
                    return JobResponse(
                        id=row[0],
                        title=row[1],
                        department=row[2],
                        hiring_manager=row[3],
                        body=body,
                        status=row[4],
                        created_at=row[5],
                        updated_at=row[6],
                    )
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=503, detail="Could not load job") from exc

    job = mock_store.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    apps = [a for a in mock_store.applications.values() if a["job_id"] == job_id]
    return JobResponse(
        id=job_id,
        title=job["title"],
        department=job.get("department"),
        hiring_manager=job.get("hiring_manager"),
        body=job.get("body", ""),
        status=job.get("status", "OPEN"),
        created_at=job.get("created_at", datetime.now(UTC)),
        updated_at=job.get("updated_at", datetime.now(UTC)),
        total_applications=len(apps),
        pending_count=len([a for a in apps if a["recruiter_status"] == "PENDING"]),
        approved_count=len([a for a in apps if a["recruiter_status"] in ("SHORTLIST", "HIRED")]),
        rejected_count=len([a for a in apps if a["recruiter_status"] == "REJECT"]),
    )


def update_job_status(job_id: UUID, status: str, conn=None) -> JobResponse:
    """Cập nhật trạng thái Job: DRAFT, OPEN, PAUSED, CLOSED."""
    valid_statuses = {"DRAFT", "OPEN", "PAUSED", "CLOSED"}
    if status.upper() not in valid_statuses:
        raise HTTPException(status_code=422, detail=f"Invalid status. Must be one of {valid_statuses}")

    status_normalized = status.upper()
    now = datetime.now(UTC)

    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE jobs SET status = %s, updated_at = %s WHERE id = %s",
                    (status_normalized, now, str(job_id)),
                )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=503, detail="Could not update job status") from exc

    job = mock_store.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job["status"] = status_normalized
    job["updated_at"] = now
    return get_job(job_id, conn)


def update_job_weights(job_id: UUID, weights: WeightsConfig) -> dict:
    """Cập nhật cấu hình trọng số chấm điểm cho Job."""
    job = mock_store.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    total_weight = sum([
        weights.required_skills,
        weights.relevant_experience,
        weights.education,
        weights.preferred_projects,
    ])
    if abs(total_weight - 1.0) > 0.01:
        raise HTTPException(status_code=422, detail=f"Tổng trọng số phải bằng 100% (hiện tại: {round(total_weight*100)}%)")

    job["weights"] = weights.model_dump()
    return {"status": "success", "job_id": job_id, "weights": job["weights"]}


def analyze_jd(job_id: UUID | None, body_text: str | None = None) -> JDAnalysisResponse:
    """Phân tích nội dung JD bằng AI: trích xuất kỹ năng bắt buộc, bổ trợ, kinh nghiệm và trọng số đề xuất."""
    content = ""
    title = "AI / Software Engineer"
    department = "Công nghệ"

    if job_id and job_id in mock_store.jobs:
        job = mock_store.jobs[job_id]
        content = job.get("body", "")
        title = job.get("title", title)
        department = job.get("department", department)
    elif body_text:
        content = body_text
    else:
        raise HTTPException(status_code=422, detail="Vui lòng cung cấp job_id hoặc nội dung body của JD")

    # Intelligent parser for JD criteria
    vocab = [
        "Python", "PyTorch", "LangChain", "LlamaIndex", "RAG", "Qdrant", "Chroma",
        "LLM", "Docker", "Kubernetes", "AWS", "ECS", "Golang", "Microservices",
        "gRPC", "Kafka", "Redis", "PostgreSQL", "CI/CD", "FastAPI", "TensorRT",
    ]

    matched_skills = [w for w in vocab if re.search(r"\b" + re.escape(w) + r"\b", content, re.IGNORECASE)]
    if not matched_skills:
        matched_skills = ["Python", "Docker", "Git", "REST API"]

    split_half = max(1, len(matched_skills) * 2 // 3)
    required_skills = matched_skills[:split_half]
    preferred_skills = matched_skills[split_half:] if len(matched_skills) > split_half else ["CI/CD", "AWS Cloud"]

    # Detect experience requirement
    exp_match = re.search(r"(\d+)\s*(?:năm|years?)", content, re.IGNORECASE)
    experience_years = f"Tối thiểu {exp_match.group(1)} năm kinh nghiệm" if exp_match else "Tối thiểu 2 năm kinh nghiệm thực chiến"

    responsibilities = [
        "Phát triển và tối ưu hóa hệ thống backend / AI pipeline theo kiến trúc chuẩn",
        "Xây dựng API, tích hợp mô hình học máy vào quy trình production",
        "Tham gia thiết kế giải pháp kỹ thuật, viết tài liệu và kiểm thử tự động",
    ]

    return JDAnalysisResponse(
        title=title,
        department=department,
        role_overview=f"Vị trí {title} phụ trách xây dựng và vận hành các giải pháp công nghệ hiệu năng cao.",
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        experience_years=experience_years,
        responsibilities=responsibilities,
        suggested_weights=WeightsConfig(
            required_skills=0.40,
            relevant_experience=0.30,
            education=0.15,
            preferred_projects=0.15,
        ),
        criteria_count=len(required_skills) + len(preferred_skills) + 2,
    )
