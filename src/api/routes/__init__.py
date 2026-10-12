from fastapi import APIRouter, Depends, HTTPException

from src.agents.graph import agent
from src.api.routes import (
    analytics,
    auth,
    candidates,
    documents,
    interviews,
    jobs,
    manager_insights,
    matching,
    recommendations,
    resumes,
    screenings,
    talent_pool,
    target_profiles,
)
from src.core.access import authorize_resource
from src.models.schemas import ChatRequest, ChatResponse

# Public routes (no token required)
public_router = APIRouter()
public_router.include_router(auth.router)

# Protected routes (require valid authenticated user: Recruiter, Admin, or Hiring Manager)
router = APIRouter(dependencies=[Depends(authorize_resource, scope="function")])

# Core Recruitment Pipeline Routes
router.include_router(jobs.router)
router.include_router(target_profiles.router)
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
router.include_router(manager_insights.router)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Chat với AI agent."""
    try:
        result = await agent.ainvoke({"query": request.message})
        return ChatResponse(
            response=result.get("response", ""),
            analysis=result.get("analysis", ""),
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Agent request failed") from None


@router.get("/status")
async def agent_status():
    """Kiểm tra trạng thái agent."""
    return {"status": "ready", "agent": "LangGraph Agent v1.0"}
