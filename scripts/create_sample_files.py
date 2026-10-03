"""Generate realistic sample JDs and CVs (PDF and DOCX) in data/samples/."""

import os
from pathlib import Path
import fitz
import docx

OUTPUT_DIR = Path("data/samples")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def create_pdf(file_path: Path, title: str, lines: list[str]):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4 size

    # Header / Name
    page.insert_text((50, 60), title, fontsize=18, fontname="helv", fill=(0.1, 0.2, 0.5))

    y = 95
    for line in lines:
        if line.startswith("## "):
            y += 10
            page.insert_text((50, y), line[3:], fontsize=13, fontname="helv", fill=(0.2, 0.3, 0.6))
            y += 20
        elif line.startswith("- "):
            page.insert_text((65, y), line, fontsize=10, fontname="helv", fill=(0.15, 0.15, 0.15))
            y += 16
        else:
            page.insert_text((50, y), line, fontsize=10, fontname="helv", fill=(0.15, 0.15, 0.15))
            y += 16
    doc.save(file_path)
    doc.close()
    print(f"Created PDF: {file_path}")


def create_docx(file_path: Path, title: str, sections: list[tuple[str, list[str]]]):
    doc = docx.Document()
    doc.add_heading(title, level=1)
    for heading, items in sections:
        if heading:
            doc.add_heading(heading, level=2)
        for item in items:
            if item.startswith("- "):
                doc.add_paragraph(item[2:], style="List Bullet")
            else:
                doc.add_paragraph(item)
    doc.save(file_path)
    print(f"Created DOCX: {file_path}")


def main():
    # 1. JD: Senior AI Engineer
    jd_ai_lines = [
        "Department: AI & Engineering | Location: Hanoi / Hybrid",
        "## Job Overview",
        "We are looking for a Senior AI Engineer to design and deploy agentic AI pipelines and RAG systems.",
        "## Required Skills",
        "- Python, PyTorch, LangChain, LangGraph, LLM integration",
        "- Vector databases (Chroma, pgvector), Embedding models",
        "- PostgreSQL, Docker, FastAPI REST APIs",
        "## Experience & Qualifications",
        "- At least 3 years of hands-on software development experience with Python.",
        "- Bachelor degree in Computer Science, IT, or related technical field.",
        "## Preferred Skills",
        "- Experience with Google GenAI / Gemini, OpenAI API, prompt engineering.",
        "- Experience deploying AI applications on Cloud (AWS / GCP / Cloudflare).",
    ]
    create_pdf(OUTPUT_DIR / "JD_Senior_AI_Engineer.pdf", "Senior AI Engineer", jd_ai_lines)
    create_docx(
        OUTPUT_DIR / "JD_Senior_AI_Engineer.docx",
        "Senior AI Engineer",
        [
            ("Job Overview", ["We are looking for a Senior AI Engineer to design and deploy agentic AI pipelines and RAG systems."]),
            ("Required Skills", ["- Python, PyTorch, LangChain, LangGraph, LLM integration", "- Vector databases (Chroma, pgvector)", "- PostgreSQL, Docker, FastAPI"]),
            ("Experience", ["- Minimum 3 years Python development experience", "- Bachelor degree in CS or equivalent"]),
            ("Preferred", ["- Experience with Gemini/OpenAI API", "- Cloud deployment experience"]),
        ],
    )

    # 2. JD: Frontend React Developer
    jd_fe_lines = [
        "Department: Product Experience | Location: Remote / Hanoi",
        "## Job Overview",
        "Join our team to build high-performance, modern recruitment and AI analytics web dashboards.",
        "## Required Skills",
        "- React, TypeScript, Next.js, HTML5, CSS3, Tailwind CSS",
        "- State management (Redux / Zustand), RESTful API integration",
        "- Responsive web design, cross-browser compatibility",
        "## Experience & Qualifications",
        "- Minimum 2 years of professional frontend web development experience.",
        "- Bachelor degree in Computer Science or relevant experience.",
        "## Preferred Skills",
        "- Experience with UI/UX design tools (Figma), Vite, Docker.",
    ]
    create_pdf(OUTPUT_DIR / "JD_Frontend_React_Developer.pdf", "Frontend React Developer", jd_fe_lines)

    # 3. CV: Nguyen Van An (Strong AI Engineer match)
    cv_an_lines = [
        "Email: nguyenvanan.ai@gmail.com | Phone: 0912345678 | Hanoi, Vietnam",
        "LinkedIn: linkedin.com/in/nguyenvanan-ai",
        "## Professional Summary",
        "Experienced AI Engineer with 4 years building production machine learning systems, LangChain RAG pipelines, and scalable APIs.",
        "## Technical Skills",
        "- Programming: Python, SQL, C++, Bash",
        "- Frameworks & Tools: PyTorch, LangChain, LangGraph, FastAPI, Docker, Git",
        "- Databases: PostgreSQL, pgvector, ChromaDB, Redis",
        "## Work Experience",
        "Senior AI Engineer — TechCorp Vietnam (2023 - Present)",
        "- Architected enterprise LLM retrieval pipeline serving 50k daily queries.",
        "- Implemented vector search and hybrid semantic ranking using pgvector.",
        "AI Developer — DataSolutions (2021 - 2023)",
        "- Developed FastAPI services and PyTorch sentiment analysis models.",
        "## Education",
        "Bachelor of Science in Computer Science — Hanoi University of Science & Technology (2017 - 2021)",
    ]
    create_pdf(OUTPUT_DIR / "CV_Nguyen_Van_An_AI_Engineer.pdf", "Nguyen Van An", cv_an_lines)

    # 4. CV: Tran Thi Bich (Strong Frontend match)
    cv_bich_lines = [
        "Email: bich.tranthi@gmail.com | Phone: 0987654321 | Da Nang, Vietnam",
        "Portfolio: github.com/tranthibich-dev",
        "## Professional Summary",
        "Creative Frontend Developer with 3 years experience building responsive, user-friendly SPA with React and TypeScript.",
        "## Technical Skills",
        "- Languages: TypeScript, JavaScript (ES6+), HTML5, CSS3",
        "- Frameworks: React, Next.js, Tailwind CSS, Redux Toolkit",
        "- Tools: Webpack, Vite, Git, Jest, Figma",
        "## Work Experience",
        "Frontend Developer — InnovateWeb (2023 - Present)",
        "- Built React TypeScript dashboards with 99.9% uptime and sub-second load times.",
        "- Integrated REST APIs and WebSockets for real-time notifications.",
        "Junior Web Developer — DigitalHub (2021 - 2023)",
        "- Developed responsive landing pages and UI components using Tailwind CSS.",
        "## Education",
        "Bachelor in Information Technology — Da Nang University of Technology (2017 - 2021)",
    ]
    create_pdf(OUTPUT_DIR / "CV_Tran_Thi_Bich_Frontend.pdf", "Tran Thi Bich", cv_bich_lines)

    # 5. CV: Le Hoang Nam (Fullstack / Backend Developer)
    cv_nam_lines = [
        "Email: nam.lehoang@gmail.com | Phone: 0905123456 | Ho Chi Minh City",
        "## Professional Summary",
        "Software Engineer with 2.5 years experience in Python, FastAPI, and React web applications.",
        "## Technical Skills",
        "- Languages: Python, JavaScript, SQL",
        "- Backend: FastAPI, Flask, PostgreSQL, Docker",
        "- Frontend: React, HTML, CSS, Bootstrap",
        "## Work Experience",
        "Software Engineer — CloudByte Solutions (2022 - Present)",
        "- Developed microservices using FastAPI and PostgreSQL.",
        "- Containerized applications using Docker and deployed with CI/CD.",
        "## Education",
        "Bachelor in Software Engineering — University of Information Technology (2018 - 2022)",
    ]
    create_pdf(OUTPUT_DIR / "CV_Le_Hoang_Nam_Fullstack.pdf", "Le Hoang Nam", cv_nam_lines)

    # 6. CV: Pham Duc Minh (DOCX format)
    create_docx(
        OUTPUT_DIR / "CV_Pham_Duc_Minh_Data.docx",
        "Pham Duc Minh",
        [
            ("", ["Email: minh.phamduc@gmail.com | Phone: 0934567890 | Hanoi"]),
            ("Professional Summary", ["Data Analyst with 2 years of experience analyzing business metrics and building predictive models."]),
            ("Technical Skills", ["- Python, SQL, Tableau, Power BI, Pandas, Scikit-learn", "- Excel, PostgreSQL, Data Visualization"]),
            ("Work Experience", [
                "Data Analyst — FinTech Hub (2023 - Present)",
                "- Built automated dashboards reducing reporting time by 40%.",
                "- Analyzed customer retention data using SQL and Pandas.",
            ]),
            ("Education", ["Bachelor in Economics & Data Analysis — National Economics University"]),
        ],
    )

    print("\nAll sample files created successfully in:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()
