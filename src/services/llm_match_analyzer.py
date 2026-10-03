from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field, ValidationError

from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import InterviewQuestionSuggestion, MatchAnalysisResponse
from src.services.llm import get_llm


class MatchNarrative(BaseModel):
    strengths: list[str] = Field(default_factory=list, max_length=8)
    gaps: list[str] = Field(default_factory=list, max_length=8)
    explanation: str = Field(min_length=1, max_length=2000)
    interview_questions: list[InterviewQuestionSuggestion] = Field(default_factory=list, max_length=9)


class LLMAnalysisError(RuntimeError):
    pass


SYSTEM_PROMPT = """
Bạn là chuyên gia tuyển dụng giải thích kết quả matching CV–JD.

Quy tắc:
- Fit Score và các criterion score đã được thuật toán xác định; không được sửa điểm.
- Chỉ kết luận từ dữ liệu CV, JD và evidence được cung cấp; không suy đoán.
- Nêu rõ điểm mạnh, khoảng trống và điều cần xác minh.
- Câu hỏi phỏng vấn phải chia mức 1–3 và tập trung vào gap/bằng chứng yếu.
- Không đưa ra quyết định tuyển dụng cuối cùng; đây là công cụ hỗ trợ HR.
""".strip()


class LLMMatchAnalyzer:
    def __init__(self, llm: Any | None = None) -> None:
        self._llm = llm or get_llm()
        self._structured_llm = self._llm.with_structured_output(MatchNarrative)

    async def enhance(
        self,
        result: MatchAnalysisResponse,
        cv: StructuredCV,
        jd: StructuredJD,
    ) -> MatchAnalysisResponse:
        payload = {
            "fixed_score": result.fit_score,
            "criteria": [item.model_dump(mode="json") for item in result.criteria],
            "deterministic_strengths": result.strengths,
            "deterministic_gaps": result.gaps,
            "cv": cv.model_dump(mode="json"),
            "jd": jd.model_dump(mode="json"),
        }
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Hãy giải thích kết quả matching sau:\n{payload}"),
        ]
        try:
            response = await self._structured_llm.ainvoke(messages)
            narrative = response if isinstance(response, MatchNarrative) else MatchNarrative.model_validate(response)
        except (ValidationError, TypeError, ValueError) as exc:
            raise LLMAnalysisError("LLM returned an invalid matching analysis") from exc
        except Exception as exc:
            raise LLMAnalysisError("LLM matching analysis failed") from exc
        return result.model_copy(
            update={
                "strengths": narrative.strengths or result.strengths,
                "gaps": narrative.gaps or result.gaps,
                "explanation": narrative.explanation,
                "interview_questions": narrative.interview_questions or result.interview_questions,
            }
        )
