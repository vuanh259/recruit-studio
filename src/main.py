from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes import router
from src.api.routes.accounts import router as accounts_router
from src.config import get_settings
from src.core.tracing import tracing_enabled
from src.services.evidence_validator import UnsafeDocumentError
from src.services.security_controls import SecurityLimitsMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    print(f"Starting {settings.app_name} in {settings.app_env} mode")
    print(f"LangSmith backend tracing: {'enabled' if tracing_enabled() else 'disabled'}")
    yield
    print("Shutting down...")


app = FastAPI(
    title="AI20K Agent",
    description="AI Agent built with LangGraph",
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
for default_origin in ("http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:8001", "http://127.0.0.1:8001"):
    if default_origin not in origins:
        origins.append(default_origin)


app.add_middleware(SecurityLimitsMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.exception_handler(UnsafeDocumentError)
async def unsafe_document_handler(_request, _exc):
    return JSONResponse(status_code=422, content={"detail": "INJECTION: JD/criteria rejected by security guard"})


app.include_router(accounts_router, prefix="/api/v1")

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/", include_in_schema=False)
@app.get("/login", include_in_schema=False)
@app.get("/register", include_in_schema=False)
@app.get("/admin/users", include_in_schema=False)
@app.get("/dashboard", include_in_schema=False)
@app.get("/workflow", include_in_schema=False)
@app.get("/jds", include_in_schema=False)
@app.get("/candidates", include_in_schema=False)
@app.get("/approved", include_in_schema=False)
@app.get("/results", include_in_schema=False)
@app.get("/analytics", include_in_schema=False)
@app.get("/pool", include_in_schema=False)
async def frontend():
    # React is built with Vite into /static/dist; browser routes share its entry point.
    return FileResponse(frontend_dir / "dist" / "index.html")


@app.get("/health")
async def health():
    from src.services.screening_engine import get_screening_engine
    engine = get_screening_engine()
    ai_configured = bool(
        settings.openai_api_key if settings.ai_provider == "openai" else settings.google_api_key
    )
    return {
        "status": "ok",
        "env": settings.app_env,
        "ai_mode": settings.ai_mode,
        "ai_provider": settings.ai_provider,
        "ai_configured": ai_configured,
        "model": settings.active_model_name,
        "embedding_model": settings.active_embedding_model,
        "screening_engine": engine.version,
        "screening_model": engine.model,
    }
