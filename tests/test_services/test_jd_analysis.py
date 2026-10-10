import pytest

from src.services import job_service


@pytest.mark.asyncio
async def test_common_jd_analysis_uses_full_parser(monkeypatch):
    from unittest.mock import AsyncMock

    from src.models.jd import EducationRequirement, ExperienceRequirement, SkillRequirement, StructuredJD

    parsed = StructuredJD(
        required_skills=[SkillRequirement(name="Python")],
        experience_requirements=[ExperienceRequirement(minimum_years_total=3)],
        education_requirements=[EducationRequirement(minimum_level="Đại học")],
    )
    parse = AsyncMock(return_value=parsed)
    monkeypatch.setattr(job_service.JDParser, "parse", parse)
    result = await job_service.analyze_jd(body_text="""Yêu cầu năng lực
Thành thạo Python, Docker và Kubernetes để triển khai mô hình.
Tối thiểu 3 năm kinh nghiệm liên quan MLOps và AWS.
Tốt nghiệp đại học ngành Công nghệ thông tin.
""")
    assert "Python" in result.required_skills
    assert result.experience_requirements
    assert result.education_requirements
    parse.assert_awaited_once()
