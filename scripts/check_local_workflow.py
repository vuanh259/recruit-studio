"""Exercise local HTTP endpoints with fictional data and real Neon/Supabase.

Creates a labelled demo job/application and leaves it available for UI review.
Run the backend with AI_MODE=demo before running this script.
"""
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx

from scripts.create_local_demo_files import JD
from scripts.create_local_demo_files import main as create_files
from src.core.config import settings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--main-ui", action="store_true", help="Use the same processing endpoints as the main 4-step UI")
    args = parser.parse_args()
    create_files()
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    with httpx.Client(base_url=args.base_url, timeout=90, headers={"Authorization": f"Bearer {settings.HR_API_TOKEN}"}) as c:
        health = c.get("/health").json()
        assert health.get("ai_mode") == "demo", "Run server with AI_MODE=demo first"

        def call(method, path, **kwargs):
            r = c.request(method, "/api/v1" + path, **kwargs)
            if r.is_error:
                raise RuntimeError(f"{method} {path}: HTTP {r.status_code}: {r.text[:500]}")
            print(f"PASS {method} {path}")
            return r.json()

        call("GET", "/status")
        job = call("POST", "/jobs", json={"title": f"LOCAL E2E {stamp}", "body": JD, "status": "OPEN"})
        if not args.main_ui:
            call("POST", f"/documents/jobs/{job['id']}/jd/process", json={"embed": True})
        analysis = call("POST", f"/jobs/{job['id']}/analyze")
        call("POST", f"/jobs/{job['id']}/criteria", json={
            "required_skills": analysis["required_skills"],
            "preferred_skills": analysis["preferred_skills"],
            "experience_requirements": [analysis["experience_years"]] if analysis["experience_years"] else [],
            "education_requirements": [],
        })
        confirmed = call("GET", f"/jobs/{job['id']}/criteria")
        assert confirmed["confirmed"]
        call("PUT", f"/jobs/{job['id']}/weights", json={"required_skills": 0.4,
             "relevant_experience": 0.3, "education": 0.15, "preferred_projects": 0.15})
        content = Path("frontend/samples/local-demo-cv.pdf").read_bytes()
        uploaded = call("POST", "/resumes/upload", data={"job_id": job["id"], "candidate_name": "Local E2E Candidate",
                        "candidate_email": f"local-e2e-{stamp}@example.test"},
                        files={"file": ("local-demo-cv.pdf", content, "application/pdf")})
        assert uploaded["drive_file_id"].startswith("supabase:")
        stream = c.get("/api/v1/resumes/stream/" + uploaded["drive_file_id"])
        assert stream.status_code == 200 and stream.content == content
        print("PASS Supabase download matches original bytes")
        if args.main_ui:
            processed = call("POST", f"/resumes/{uploaded['resume_id']}/process")
            assert processed["status"] == "READY"
        else:
            call("POST", f"/documents/resumes/{uploaded['resume_id']}/process", json={"embed": True})
        application = uploaded["application_id"]
        matched = call("POST", f"/applications/{application}/screening", headers={"Idempotency-Key": str(uuid4())})
        detail = call("GET", f"/applications/{application}/screening")
        assert detail["criteria"], "Matching did not persist criterion evidence"
        call("POST", f"/applications/{application}/criteria/{detail['criteria'][0]['key']}/review", json={"review": "accepted"})
        call("POST", f"/applications/{application}/decision", json={"status": "SHORTLIST", "reason": "Fictional local test", "reason_category": "OTHER"})
        questions = call("POST", f"/applications/{application}/interviews/generate")
        for q in questions:
            call("PUT", f"/interviews/{q['id']}/score", json={"score": 4, "notes": "Fictional local test"})
        scorecard = call("GET", f"/applications/{application}/scorecard")
        assert float(scorecard["average_score"]) == 4
        answer = {"sources": []}
        if not args.main_ui:
            answer = call("POST", "/documents/answer", json={"query": "Python FastAPI experience", "limit": 3})
            assert answer["sources"] and answer["model"] == "demo-local-v1"
        applicants = call("GET", f"/jobs/{job['id']}/candidates")
        assert applicants[0]["recruiter_status"] == "SHORTLIST"
        assert applicants[0]["fit_score"] == matched["fit_score"]
        call("GET", f"/analytics/campaign/{job['id']}")
        summary = {"job_id": job["id"], "title": job["title"], "application_id": application,
                   "resume_id": uploaded["resume_id"], "fit_score": matched["fit_score"],
                   "interview_average": scorecard["average_score"], "rag_sources": len(answer["sources"])}
        Path("local-workflow-result.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
