from fastapi import FastAPI

from src.api.routes import resumes

app = FastAPI(title="T-104 AI Screening API")
app.include_router(resumes.router, prefix="/api")


@app.get("/")
def health_check():
    return {"status": "ok", "service": "T-104 AI Screening Agent"}
