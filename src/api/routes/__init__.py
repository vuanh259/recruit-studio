from fastapi import APIRouter, Depends, HTTPException

from src.agents.graph import agent
from src.api.routes import (
    analytics,
    candidates,
    documents,
    interviews,
    jobs,
    matching,
    recommendations,
    resumes,
    screenings,
    talent_pool,
)
from src.core.auth import get_hr
from src.models.schemas import ChatRequest, ChatResponse

router = APIRouter(dependencies=[Depends(get_hr, scope="function")])

# Core Recruitment Pipeline Routes
router.include_router(jobs.router)
router.include_router(candidates.router)
router.include_router(screenings.router)
router.include_router(interviews.router)
router.include_router(analytics.router)
router.include_router(talent_pool.router)
router.include_router(matching.router)
router.include_router(documents.router)

# Resume & Talent Rediscovery Routes
router.include_router(resumes.router)
router.include_router(recommendations.router)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Chat với AI agent."""
    try:
        result = await agent.ainvoke({"query": request.message})
        return ChatResponse(
            response=result.get("response", ""),
            analysis=result.get("analysis", ""),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def agent_status():
    """Kiểm tra trạng thái agent."""
    return {"status": "ready", "agent": "LangGraph Agent v1.0"}
