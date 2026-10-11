import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from src.models.jd import StructuredJD
from src.services import jd_parser
from src.services.jd_parser import JDParser, JDParsingError


@pytest.mark.asyncio
@pytest.mark.parametrize("provider_timeout,total_cap", [(0.01, 120), (999, 0.01)])
async def test_jd_deadline_cancels_provider_including_retries(monkeypatch, provider_timeout, total_cap):
    cancelled = asyncio.Event()

    class SlowRunnable:
        async def ainvoke(self, messages):
            try:
                await asyncio.sleep(10)
            finally:
                cancelled.set()

    monkeypatch.setattr(jd_parser, "get_settings", lambda: SimpleNamespace(llm_timeout_seconds=provider_timeout))
    monkeypatch.setattr(jd_parser, "MAX_JD_PARSE_SECONDS", total_cap)
    parser = JDParser(llm=FakeLLM(SlowRunnable()))
    with pytest.raises(JDParsingError) as error:
        await parser.parse(_valid_jd_text())
    assert error.value.code == "JD_PARSE_TIMEOUT"
    assert cancelled.is_set()


class FakeStructuredRunnable:
    """Fake runnable lưu messages và trả response do từng test cấu hình."""

    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.messages: list[Any] = []

    async def ainvoke(self, messages: list[Any]) -> Any:
        self.messages = messages
        if self.error:
            raise self.error
        return self.response


class FakeLLM:
    """Fake LLM mô phỏng interface structured output mà JDParser cần."""

    def __init__(self, runnable: FakeStructuredRunnable) -> None:
        self.runnable = runnable
        self.requested_schema: type[StructuredJD] | None = None

    def with_structured_output(self, schema: type[StructuredJD]) -> FakeStructuredRunnable:
        self.requested_schema = schema
        return self.runnable


def _valid_jd_text() -> str:
    return (
        "Job description: Backend Developer. Responsibilities include designing REST "
        "APIs and maintaining services. Required skills are Python and FastAPI. "
        "PostgreSQL experience is preferred. Candidates need two years of experience."
    )


@pytest.mark.asyncio
async def test_parse_jd_dict_into_structured_jd() -> None:
    """Provider trả dict phải được validate và chuyển thành StructuredJD."""
    runnable = FakeStructuredRunnable(
        response={
            "job_title": "Backend Developer",
            "responsibilities": ["Design REST APIs"],
            "required_skills": [{"name": "Python"}, {"name": "FastAPI"}],
            "preferred_skills": [{"name": "PostgreSQL"}],
            "experience_requirements": [{"minimum_years_total": 2}],
        },
    )
    llm = FakeLLM(runnable)

    result = await JDParser(llm=llm).parse(_valid_jd_text())

    assert isinstance(result, StructuredJD)
    assert result.job_title == "Backend Developer"
    assert [skill.name for skill in result.required_skills] == ["Python", "FastAPI"]
    assert result.preferred_skills[0].name == "PostgreSQL"
    assert llm.requested_schema is StructuredJD
    assert "tuyệt đối không suy đoán" in runnable.messages[0].content


@pytest.mark.asyncio
async def test_parse_jd_accepts_structured_jd_instance() -> None:
    """Structured output chuẩn được giữ dữ liệu nhưng trả bản sao đã xử lý."""
    expected = StructuredJD(job_title="Backend Developer")
    parser = JDParser(llm=FakeLLM(FakeStructuredRunnable(response=expected)))

    result = await parser.parse(_valid_jd_text())

    assert result == expected
    assert result is not expected


@pytest.mark.asyncio
async def test_reject_short_jd_before_calling_llm() -> None:
    """Input quá ngắn phải bị chặn trước để không tốn một lần gọi LLM."""
    runnable = FakeStructuredRunnable(response=StructuredJD())
    parser = JDParser(llm=FakeLLM(runnable))

    with pytest.raises(JDParsingError) as error:
        await parser.parse("Backend Developer")

    assert error.value.code == "JD_TEXT_TOO_SHORT"
    assert runnable.messages == []


@pytest.mark.asyncio
async def test_reject_invalid_llm_structure() -> None:
    """Output vi phạm constraint Pydantic phải trở thành lỗi nghiệp vụ rõ ràng."""
    parser = JDParser(
        llm=FakeLLM(
            FakeStructuredRunnable(
                response={
                    "required_skills": [
                        {"name": "Python", "minimum_years": -1},
                    ],
                },
            ),
        ),
    )

    with pytest.raises(JDParsingError) as error:
        await parser.parse(_valid_jd_text())

    assert error.value.code == "INVALID_JD_STRUCTURE"


@pytest.mark.asyncio
async def test_wrap_llm_provider_error() -> None:
    """Lỗi provider được ẩn chi tiết nhưng vẫn giữ exception gốc làm nguyên nhân."""
    parser = JDParser(
        llm=FakeLLM(
            FakeStructuredRunnable(error=RuntimeError("provider unavailable")),
        ),
    )

    with pytest.raises(JDParsingError) as error:
        await parser.parse(_valid_jd_text())

    assert error.value.code == "JD_PARSE_FAILED"
    assert isinstance(error.value.__cause__, RuntimeError)


@pytest.mark.asyncio
async def test_parse_jd_normalizes_skills_and_filters_evidence() -> None:
    """JD parser chuẩn hóa cả must-have/preferred và loại evidence bịa."""
    runnable = FakeStructuredRunnable(
        response={
            "required_skills": [
                {
                    "name": "Fast API",
                    "evidence": [{"text": "Required skills are Python and FastAPI"}],
                },
            ],
            "preferred_skills": [
                {
                    "name": "Postgres",
                    "evidence": [{"text": "Oracle certification is mandatory"}],
                },
            ],
        },
    )

    result = await JDParser(llm=FakeLLM(runnable)).parse(_valid_jd_text())

    assert result.required_skills[0].normalized_name == "fastapi"
    assert result.preferred_skills[0].normalized_name == "postgresql"
    assert len(result.required_skills[0].evidence) == 1
    assert result.preferred_skills[0].evidence == []



@pytest.mark.asyncio
async def test_jd_parser_requests_deterministic_temperature(monkeypatch):
    from unittest.mock import Mock

    from src.services import jd_parser

    calls = {}

    def fake_get_llm(**kwargs):
        calls.update(kwargs)
        structured = Mock()
        structured.ainvoke = Mock(side_effect=RuntimeError("stop after the factory call"))
        llm = Mock()
        llm.with_structured_output.return_value = structured
        return llm

    monkeypatch.setattr(jd_parser, "get_llm", fake_get_llm)
    with pytest.raises(JDParsingError):
        await jd_parser.JDParser().parse("Backend Developer. Required: Python, FastAPI, PostgreSQL. " * 3)

    assert calls == {"temperature": 0.0}


def test_jd_change_is_flagged_only_when_both_versions_are_known():
    from src.services.job_service import jd_changed_since_confirmation

    assert jd_changed_since_confirmation(2, 3) is True
    assert jd_changed_since_confirmation(3, 3) is False
    assert jd_changed_since_confirmation(None, 3) is False
