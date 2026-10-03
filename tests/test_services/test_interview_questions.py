from src.services import interview_service


def test_interview_covers_technical_gaps_and_level_expectation():
    criteria = [
        {"label": "Python", "state": "match", "category": "SKILL"},
        {"label": "PyTorch", "state": "warn", "category": "SKILL"},
        {"label": "SQL", "state": "warn", "category": "SKILL"},
        {"label": "Phán đoán và đánh đổi", "state": "unknown", "category": "OTHER"},
    ]

    selected = interview_service._select_question_criteria(criteria)

    assert [item["label"] for item in selected] == ["PyTorch", "SQL", "Phán đoán và đánh đổi"]
    seed = interview_service._seed(
        {"cv_text": "Tôi xây pipeline RAG cho 200.000 tài liệu.", "jd_body": "Cần dẫn dắt AI production."},
        selected[-1], 3,
    )
    assert seed["behavioral"] is True
    assert seed["cv_excerpt"] == ""
    assert "phán đoán và đánh đổi" in interview_service._fallback_question(seed).lower()
    assert interview_service._reason(seed).startswith("Xác minh năng lực theo cấp bậc:")


def test_questions_use_actual_cv_claim_and_jd_requirement(monkeypatch):
    monkeypatch.setattr(interview_service, "_llm_enabled", lambda: False)
    detail = {
        "cv_text": "Tôi xây pipeline RAG cho 200.000 tài liệu, dùng hybrid search và reranker.\nTheo dõi recall@10 đạt 0,84.",
        "jd_body": "Cần xây hệ thống RAG production với retrieval, evaluation và monitoring.",
        "criteria": [{"label": "RAG production", "state": "match", "quote": "Tôi xây pipeline RAG cho 200.000 tài liệu, dùng hybrid search và reranker."}],
    }
    seed = interview_service._seed(detail, detail["criteria"][0], 2)
    first = interview_service._draft_questions([seed])[0]
    changed = interview_service._draft_questions([{**seed, "variant": 1}], previous=first)[0]

    assert "200.000 tài liệu" in first
    assert "RAG production" in first
    assert first != changed
    assert "200.000 tài liệu" in changed
    assert "CV ghi" not in first


def test_missing_experience_is_a_topic_to_verify_not_question_wording(monkeypatch):
    monkeypatch.setattr(interview_service, "_llm_enabled", lambda: False)
    detail = {
        "cv_text": "Xây hệ thống phân loại ảnh sản phẩm bằng CNN và đánh giá F1-score trên tập test.",
        "jd_body": "Yêu cầu dùng PyTorch để huấn luyện, theo dõi checkpoint và triển khai inference.",
        "criteria": [{"label": "Thiếu kinh nghiệm với các AI/ML Frameworks như TensorFlow hoặc PyTorch.", "state": "warn", "quote": None}],
    }
    seed = interview_service._seed(detail, detail["criteria"][0], 1)
    question = interview_service._draft_questions([seed])[0]

    assert seed["criterion"].startswith("các AI/ML Frameworks")
    assert "Thiếu kinh nghiệm" not in question
    assert "phân loại ảnh sản phẩm" in question
    assert "framework" in question.lower()


def test_refresh_keeps_scored_questions(monkeypatch):
    existing = [
        {"id": "scored", "criterion": "Git", "level": 1, "variant_version": 0, "score": 4, "notes": None, "question": "Old scored"},
        {"id": "open", "criterion": "Thiếu kinh nghiệm với Git", "level": 2, "variant_version": 0, "score": None, "notes": None, "question": "Old generic"},
    ]
    detail = {"cv_text": "Xây pipeline xử lý ảnh sản phẩm bằng Python và Docker.",
              "jd_body": "Yêu cầu sử dụng Git để kiểm soát phiên bản mã nguồn.", "criteria": []}
    updated = []
    monkeypatch.setattr(interview_service, "one", lambda *_args: {"id": "app", "recruiter_status": "SHORTLIST"})
    monkeypatch.setattr(interview_service, "get_interview_questions", lambda *_args: existing)
    monkeypatch.setattr(interview_service, "get_screening_detail", lambda *_args: detail)
    monkeypatch.setattr(interview_service, "_llm_enabled", lambda: False)
    monkeypatch.setattr(interview_service, "execute", lambda _conn, _sql, params: updated.append(params))

    interview_service.refresh_unscored_questions("app", object())

    assert len(updated) == 1
    assert updated[0][-1] == "open"
    assert "Thiếu kinh nghiệm" not in updated[0][0]
