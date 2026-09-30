import pytest

from src.config import get_settings
from src.models.matching import MatchAnalysisRequest
from src.services.cv_parser import CVParser
from src.services.embeddings import get_embeddings
from src.services.jd_parser import JDParser
from src.services.match_analysis_pipeline import run_match_analysis


@pytest.mark.asyncio
async def test_demo_parsing_matching_and_embeddings_without_provider(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_mode", "demo")
    monkeypatch.setattr(settings, "google_api_key", "")
    cv = await CVParser().parse(
        "Local Candidate\nTECHNICAL SKILLS: Python, SQL, FastAPI.\n"
        "WORK EXPERIENCE: Built Python services and SQL queries. EDUCATION: Computer Science."
    )
    jd = await JDParser().parse(
        "JOB DESCRIPTION: Backend Engineer. We are looking for a developer.\n"
        "JOB REQUIREMENTS: Python and SQL. JOB RESPONSIBILITIES: Build reliable APIs."
    )
    result = await run_match_analysis(MatchAnalysisRequest(cv=cv, jd=jd, use_embeddings=True, enhance_with_llm=True))
    assert result.fit_score == 100
    assert "[DEMO]" in result.explanation
    embeddings = get_embeddings()
    first = await embeddings.aembed_query("Python SQL")
    assert first == await embeddings.aembed_query("Python SQL")
    assert len(first) == 64
    assert settings.active_embedding_model == "demo-hash-v1"
    assert settings.active_model_name == "demo-local-v1"
