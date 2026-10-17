import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from src.api.routes import router
from src.api.routes.accounts import router as accounts_router
from src.config import get_settings
from src.core.database import close_connection_pool, workspace_connection
from src.core.tracing import tracing_enabled
from src.services.evidence_validator import UnsafeDocumentError
from src.services.security_controls import SecurityLimitsMiddleware

logging.basicConfig(level=get_settings().log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("Starting %s in %s mode", settings.app_name, settings.app_env)
    logger.info("LangSmith backend tracing: %s", "enabled" if tracing_enabled() else "disabled")
    from src.services.hm_reason_queue import start_worker, stop_worker
    start_worker()
    try:
        yield
    finally:
        stop_worker()
        close_connection_pool()
        logger.info("Shutting down")


app = FastAPI(
    title="Recruit Studio API",
    description="API tuyển dụng: JD, CV, matching và phỏng vấn.",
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
async def unsafe_document_handler(_request: Request, _exc: UnsafeDocumentError) -> JSONResponse:
    """Return the stable rejection response for unsafe JD or criteria content."""
    return JSONResponse(status_code=422, content={"detail": "INJECTION: JD/criteria rejected by security guard"})


app.include_router(accounts_router, prefix="/api/v1")

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static/dist", StaticFiles(directory=frontend_dir / "dist", check_dir=False), name="static")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    icon_path = frontend_dir / "src" / "assets" / "brand" / "hirebrief-light.png"
    if icon_path.exists():
        return FileResponse(icon_path, media_type="image/png")
    return Response(status_code=204)


@app.get("/.well-known/{rest_of_path:path}", include_in_schema=False)
async def chrome_devtools_well_known(rest_of_path: str):
    return Response(content="{}", media_type="application/json")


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


@app.get("/health/db")
def database_health():
    """Exercise the configured database without exposing connection details."""
    try:
        with workspace_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SET LOCAL statement_timeout = '5s'")
                cur.execute("SELECT 1")
                if cur.fetchone() != (1,):
                    raise RuntimeError("Unexpected database probe result")
    except Exception:
        # Do not expose credentials, hostnames, or database error messages.
        logger.warning("Database health probe failed")
        return JSONResponse(status_code=503, content={"status": "unavailable"},
                            headers={"Cache-Control": "no-store"})
    return JSONResponse(content={"status": "ok"}, headers={"Cache-Control": "no-store"})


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
@app.get("/pool", include_in_schema=False)
@app.get("/guide", include_in_schema=False)
async def frontend():
    # React is built with Vite into /static/dist; browser routes share its entry point.
    # no-cache makes browsers revalidate the entry page, so a new build shows up on the next load;
    # the hashed assets it references can still be cached.
    return FileResponse(frontend_dir / "dist" / "index.html", headers={"Cache-Control": "no-cache"})
