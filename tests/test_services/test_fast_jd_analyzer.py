import pytest

from src.services import job_service
from src.services.fast_jd_analyzer import quick_parse_jd


def test_quick_jd_scan_extracts_required_preferred_experience_and_education():
    jd = """Senior MLOps Engineer
Mô tả công việc: xây dựng pipeline cho hệ thống AI.
Yêu cầu năng lực
- Thành thạo Python, Docker, Kubernetes và MLflow.
- Tối thiểu 3 năm kinh nghiệm liên quan tới MLOps, AWS.
- Tốt nghiệp đại học chuyên ngành Công nghệ thông tin.
Ưu tiên
- Có kinh nghiệm với Kubeflow và Airflow là lợi thế.
Quyền lợi: bảo hiểm và đào tạo.
"""
    parsed = quick_parse_jd(jd)
    assert parsed is not None
    assert {item.name for item in parsed.required_skills} >= {"Python", "Docker", "Kubernetes", "MLflow", "MLOps", "AWS"}
    assert {item.name for item in parsed.preferred_skills} == {"Kubeflow", "Airflow"}
    assert parsed.experience_requirements[0].minimum_years_relevant == 3
    assert parsed.education_requirements
    assert parsed.seniority_level == "senior"


def test_quick_jd_scan_defers_unrecognized_criteria_to_llm():
    assert quick_parse_jd("Yêu cầu ứng viên am hiểu nghiệp vụ chuyên biệt.") is None


@pytest.mark.asyncio
async def test_common_jd_analysis_does_not_call_slow_llm(monkeypatch):
    class UnexpectedLLM:
        def __init__(self):
            raise AssertionError("LLM should not run for explicit JD criteria")

    monkeypatch.setattr(job_service, "JDParser", UnexpectedLLM)
    result = await job_service.analyze_jd(body_text="""Yêu cầu năng lực
Thành thạo Python, Docker và Kubernetes để triển khai mô hình.
Tối thiểu 3 năm kinh nghiệm liên quan MLOps và AWS.
Tốt nghiệp đại học ngành Công nghệ thông tin.
""")
    assert "Python" in result.required_skills
    assert result.experience_requirements
    assert result.education_requirements
