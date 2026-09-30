"""Generate fictional PDF fixtures for the local walkthrough."""
from pathlib import Path

import pymupdf

CV = """LOCAL DEMO CANDIDATE
local-demo@example.test
TECHNICAL SKILLS
Python, SQL, PostgreSQL, FastAPI, Docker, Git.
WORK EXPERIENCE
Backend Developer at Fictional Demo Company, 2022-2026.
Built Python and FastAPI services, tested SQL queries and deployed with Docker.
EDUCATION
Bachelor of Computer Science, Fictional Demo University.
PROJECTS
Recruitment API sandbox using PostgreSQL and Python.
This is a fictional document created only for local workflow testing.
"""
JD = """JOB DESCRIPTION: Backend Engineer
We are looking for a backend engineer for a demo recruitment workflow.
JOB RESPONSIBILITIES
Build and test APIs for the recruitment platform.
JOB REQUIREMENTS
Required skills: Python, SQL, PostgreSQL, FastAPI, Docker.
Benefits: collaborative engineering team and learning opportunities.
This is a fictional job created only for local workflow testing.
"""


def main():
    folder = Path(__file__).resolve().parents[1] / "frontend" / "samples"
    folder.mkdir(exist_ok=True)
    for name, content in [("local-demo-cv.pdf", CV), ("local-demo-jd.pdf", JD)]:
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_textbox(pymupdf.Rect(50, 50, 545, 790), content, fontsize=11)
            document.save(folder / name)
    print("Created fictional CV/JD PDFs in frontend/samples.")


if __name__ == "__main__":
    main()
