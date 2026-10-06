"""Fetch real-world data and assemble benchmark datasets for Recruit Studio."""
import json
import urllib.request
from pathlib import Path

from src.services.document_extractor import extract_document


def fetch_tinixai_jd() -> tuple[str, str]:
    """Fetch a real Vietnamese Java/Backend JD from HuggingFace."""
    url = "https://datasets-server.huggingface.co/rows?dataset=tinixai/vietnamese-job-descriptions&config=default&split=train&offset=0&limit=5"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        row = data["rows"][0]["row"]
        title = row.get("job_title", "Java Software Engineer")
        desc = row.get("job_description", "")
        reqs = row.get("requirements", "")
        full_jd = f"Tiêu đề: {title}\nMô tả công việc:\n{desc}\nYêu cầu ứng viên:\n{reqs}"
        return title, full_jd


def fetch_keerthanshetty_jd() -> tuple[str, str, list[str]]:
    """Fetch an English Data Science JD with skills from HuggingFace."""
    url = "https://datasets-server.huggingface.co/rows?dataset=keerthanshetty/resume-skill-extractor-dataset&config=default&split=train&offset=0&limit=3"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        row = data["rows"][0]["row"]
        title = row.get("title", "Data Science Director")
        desc = row.get("job_description", "")
        skills = row.get("required_skills", [])
        return title, desc, skills


def fetch_sukhrobnurali_cv() -> tuple[str, str]:
    """Fetch an English resume sample from HuggingFace."""
    url = "https://datasets-server.huggingface.co/rows?dataset=sukhrobnurali/resume-parsing-vision&config=default&split=train&offset=0&limit=3"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        row = data["rows"][0]["row"]
        pos = row.get("desired_position", "Technical Writer")
        cv_text = row.get("resume_text", "")
        return pos, cv_text


def build_dataset() -> dict:
    samples_dir = Path("data/samples")

    # 1. Local real documents from project
    cv_ai = extract_document((samples_dir / "CV_Nguyen_Van_An_AI_Engineer.pdf").read_bytes(), "CV_Nguyen_Van_An_AI_Engineer.pdf").text
    cv_fe = extract_document((samples_dir / "CV_Tran_Thi_Bich_Frontend.pdf").read_bytes(), "CV_Tran_Thi_Bich_Frontend.pdf").text
    cv_fs = extract_document((samples_dir / "CV_Le_Hoang_Nam_Fullstack.pdf").read_bytes(), "CV_Le_Hoang_Nam_Fullstack.pdf").text
    cv_data = extract_document((samples_dir / "CV_Pham_Duc_Minh_Data.docx").read_bytes(), "CV_Pham_Duc_Minh_Data.docx").text

    jd_ai = extract_document((samples_dir / "JD_Senior_AI_Engineer.pdf").read_bytes(), "JD_Senior_AI_Engineer.pdf").text
    jd_fe = extract_document((samples_dir / "JD_Frontend_React_Developer.pdf").read_bytes(), "JD_Frontend_React_Developer.pdf").text

    # 2. Remote real documents from HuggingFace
    try:
        _, tinixai_jd = fetch_tinixai_jd()
    except Exception as e:
        print(f"Warning: could not fetch tinixai JD ({e}), using fallback")
        tinixai_jd = (
            "Tiêu đề: Kỹ sư Lập trình Java\n"
            "Mô tả công việc: Phát triển hệ thống quản lý SaaS trên nền tảng đám mây.\n"
            "Yêu cầu ứng viên: Trên 3 năm kinh nghiệm lập trình Java, Spring Framework, Hibernate. "
            "Kinh nghiệm với cơ sở dữ liệu PostgreSQL hoặc MySQL. Thành thạo JavaScript và RESTful API."
        )

    cases = [
        {
            "id": "real-ai-engineer-match",
            "jd_text": jd_ai.strip(),
            "cv_text": cv_ai.strip(),
            "expected_relevant": True,
            "expected_skill_matches": {
                "Python": True,
                "PyTorch": True,
                "LangChain": True,
                "FastAPI": True,
                "Docker": True,
                "PostgreSQL": True,
            },
            "equivalent_group": "ai-group"
        },
        {
            "id": "real-frontend-react-match",
            "jd_text": jd_fe.strip(),
            "cv_text": cv_fe.strip(),
            "expected_relevant": True,
            "expected_skill_matches": {
                "React": True,
                "TypeScript": True,
                "Next.js": True,
                "Tailwind CSS": True,
            },
            "equivalent_group": "fe-group"
        },
        {
            "id": "real-frontend-vs-ai-mismatch",
            "jd_text": jd_ai.strip(),
            "cv_text": cv_fe.strip(),
            "expected_relevant": False,
            "expected_skill_matches": {
                "Python": False,
                "PyTorch": False,
                "LangChain": False,
            },
            "equivalent_group": "ai-group"
        },
        {
            "id": "real-data-analyst-vs-ai-mismatch",
            "jd_text": jd_ai.strip(),
            "cv_text": cv_data.strip(),
            "expected_relevant": False,
            "expected_skill_matches": {
                "Python": True,
                "PyTorch": False,
                "LangChain": False,
                "Docker": False,
            },
            "equivalent_group": "ai-group"
        },
        {
            "id": "tinixai-vietnam-jd-vs-fullstack-partial",
            "jd_text": tinixai_jd.strip(),
            "cv_text": cv_fs.strip(),
            "expected_relevant": False,
            "expected_skill_matches": {
                "Java": False,
                "PostgreSQL": True,
                "JavaScript": True,
            },
            "equivalent_group": "backend-group"
        }
    ]

    dataset = {
        "name": "recruit-studio-real-world-benchmark",
        "label_status": "provisional",
        "threshold": 70,
        "cases": cases
    }
    return dataset


if __name__ == "__main__":
    out_path = Path("benchmark/datasets/real_benchmark.json")
    dataset = build_dataset()
    out_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {out_path} with {len(dataset['cases'])} real cases.")
