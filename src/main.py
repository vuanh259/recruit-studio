from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.api.routes import public_router, router
from src.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    print(f"Starting {settings.app_name} in {settings.app_env} mode")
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


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(public_router, prefix="/api/v1")
app.include_router(router, prefix="/api/v1")

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/", include_in_schema=False)
@app.get("/dashboard", include_in_schema=False)
@app.get("/workflow", include_in_schema=False)
@app.get("/jds", include_in_schema=False)
@app.get("/candidates", include_in_schema=False)
@app.get("/approved", include_in_schema=False)
@app.get("/results", include_in_schema=False)
@app.get("/analytics", include_in_schema=False)
@app.get("/pool", include_in_schema=False)
async def frontend():
    return FileResponse(frontend_dir / "index.html")


@app.get("/health")
async def health():
    from src.services.screening_engine import get_screening_engine
    engine = get_screening_engine()
    return {"status": "ok", "env": settings.app_env, "ai_mode": settings.ai_mode,
            "screening_engine": engine.version, "screening_model": engine.model}
