from fastapi import HTTPException

from src.services.db_utils import execute, one, rows
from src.services.screening_service import get_screening_detail


def get_interview_questions(application_id, conn):
    one(conn, "SELECT id FROM job_applications WHERE id=%s", (str(application_id),), "Application not found")
    return rows(
        conn,
        "SELECT * FROM interview_evaluations WHERE application_id=%s ORDER BY level,question_index",
        (str(application_id),),
    )


def question_text(criterion, level, variant=0):
    templates = {
        1: ["Giải thích kiến thức nền tảng về {c}.", "Nêu một ví dụ đơn giản minh họa {c}."],
        2: [
            "Anh/chị đã áp dụng {c} trong công việc nào? Nêu kết quả và vai trò của mình.",
            "Mô tả khó khăn khi áp dụng {c} và cách anh/chị giải quyết.",
        ],
        3: [
            "Với {c}, anh/chị đánh giá các phương án và đánh đổi như thế nào?",
            "Anh/chị sẽ đo lường và cải thiện hiệu quả của {c} như thế nào?",
        ],
    }
    return templates[level][variant % 2].format(c=criterion)


def generate_interview_questions(application_id, conn):
    one(conn, "SELECT id FROM job_applications WHERE id=%s FOR UPDATE", (str(application_id),), "Application not found")
    existing = get_interview_questions(application_id, conn)
    if existing:
        return existing  # Repeated clicks never erase scored questions.
    detail = get_screening_detail(application_id, conn)
    focus = detail["gaps"] or detail["strengths"]
    if not focus:
        raise HTTPException(409, "No confirmed criteria to generate questions")
    for level in (1, 2, 3):
        criterion = focus[(level - 1) % len(focus)]
        execute(
            conn,
            "INSERT INTO interview_evaluations(application_id,level,question_index,criterion,question,priority,reason) "
            "VALUES (%s,%s,0,%s,%s,'Cao',%s)",
            (
                str(application_id),
                level,
                criterion,
                question_text(criterion, level),
                "Template question based on confirmed JD criteria",
            ),
        )
    return get_interview_questions(application_id, conn)


def regenerate_question_variant(evaluation_id, conn):
    question = one(
        conn, "SELECT * FROM interview_evaluations WHERE id=%s FOR UPDATE", (str(evaluation_id),), "Question not found"
    )
    if question["score"] is not None or question["notes"]:
        raise HTTPException(409, "A scored or annotated question cannot be replaced")
    version = question["variant_version"] + 1
    return one(
        conn,
        "UPDATE interview_evaluations SET question=%s,variant_version=%s,updated_at=now() WHERE id=%s RETURNING *",
        (question_text(question["criterion"], question["level"], version), version, str(evaluation_id)),
    )


def submit_interview_score(evaluation_id, payload, conn, actor_id):
    return one(
        conn,
        "UPDATE interview_evaluations SET score=%s,notes=%s,interviewer_id=%s,updated_at=now() WHERE id=%s RETURNING *",
        (payload.score, payload.notes, actor_id, str(evaluation_id)),
        "Question not found",
    )


def get_scorecard_summary(application_id, conn):
    return one(
        conn,
        "SELECT * FROM interview_scorecards WHERE application_id=%s",
        (str(application_id),),
        "Application not found",
    )
