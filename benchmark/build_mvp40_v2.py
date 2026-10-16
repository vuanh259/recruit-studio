"""Expand authored MVP40 annotations into a separate, provisional reference version.

Offline only. Does not import parsers/scorers, read run outputs, or call an AI provider.
The small header reader below is corpus-specific, not a replacement production parser.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

from benchmark.reference import (
    REFERENCE_ALIASES,
    CaseReference,
    CriterionExpectation,
    JDReference,
    ReferenceMetadata,
    SkillExpectation,
    SkillGroup,
    expected_score,
    score_state,
    technical_label,
)
from src.models.common import AdditionalSection, SourceEvidence
from src.models.cv import CVSkill, Education, StructuredCV, WorkExperience
from src.models.jd import (
    EducationRequirement,
    ExperienceRequirement,
    LanguageRequirement,
    SkillRequirement,
    StructuredJD,
)
from src.models.matching import MatchWeights

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "datasets/mvp40_8jd_40cv.json"
SOURCE_SHA256 = "2a1a8f8b3691006a0f9bf6cd79d9430bab5a98c803350797ba57d685605889b8"
OUTPUT = ROOT / "datasets/mvp40_8jd_40cv_v2.json"
REVIEW = ROOT / "datasets/MVP40_V2_REVIEW.md"

# Authored after reading source documents, not inferred from IDs or old predictions.
# A list inside required/preferred is one OR scoring unit; ordinary strings are AND units.
JD_SPECS = [
    {
        "id": "vi-java", "title": "Java Software Engineer - MSCV 233-2", "years": 3,
        "role": "Java Software Engineer", "location": "Hồ Chí Minh",
        "required": ["JavaScript", "jQuery", "Java", ["Spring", "Struts", "Seasar2", "Hibernate"],
                     ["PostgreSQL", "MySQL"], "Git", "GitHub", "Jenkins", "Docker", "Jmeter", "JUnit", "Selenium"],
        "preferred": ["AI-assisted development"],
        "concept_quotes": {"AI-assisted development": "Sử dụng hiệu quả các công cụ AI"},
        "experience_quote": "Trên 3 năm kinh nghiệm về kiến thức và đam mê lập trình ứng dụng web",
        "education": None,
        "languages": [("English", "Đọc hiểu tài liệu bằng tiếng Anh tốt", False)],
        "decisions": [
            "Duyệt Spring/Struts/Seasar2/Hibernate và PostgreSQL/MySQL là các nhóm OR, không phải tất cả bắt buộc.",
            "'Trên 3 năm' là >3, schema chỉ có minimum_years; mốc 3 là xấp xỉ và chưa có case biên đúng 3 năm.",
            "Đề xuất Git, GitHub, Jenkins, Docker và ba công cụ automation là các yêu cầu riêng; xác nhận danh sách có tính minh họa không.",
            "AI tools ở phần mô tả và ưu tiên được đề xuất là ưu tiên; tiếng Anh/Japanese working style không thành must-have.",
        ],
    },
    {
        "id": "vi-frontend", "title": "Middle Frontend (Thu Nhập 18-25tr/Tháng, Nguyễn Tuân - Thanh Xuân)",
        "years": 2, "role": "Frontend", "location": "Hà Nội",
        "required": ["VueJS", "JavaScript", "HTML5", ["CSS3", "SCSS"], "Tailwind", "Vue Router",
                     ["Vuex", "Pinia"], "API integration", "Figma", "Git", "CI/CD", "Frontend security",
                     "AI-assisted development"],
        "preferred": ["Unit Testing"],
        "concept_quotes": {
            "VueJS": "VueJS", "JavaScript": "JavaScript", "HTML5": "HTML5", "CSS3": "CSS3",
            "API integration": "làm việc với API", "Frontend security": "bảo mật frontend (session, cookie, token…)",
            "AI-assisted development": "Bắt buộc sử dụng AI trong công việc", "Unit Testing": "unit test",
        },
        "experience_quote": "Có tối thiểu 2 năm kinh nghiệm Frontend với Vue", "education": None,
        "languages": [],
        "decisions": [
            "Đề xuất Vuex/Pinia và CSS3/SCSS là OR; không bắt buộc đồng thời Vue 2, Nuxt 2 và Vue 3.",
            "HTML/CSS không tự chứng minh phiên bản HTML5/CSS3; Gitlab không tự chứng minh Git. Duyệt mức chặt này trước chạy.",
            "API integration và frontend security là khái niệm có bằng chứng riêng; không suy từ mọi kinh nghiệm frontend.",
            "REST/GraphQL/WebSocket/WebRTC/Supabase nằm trong mô tả, chưa biến tất cả thành must-have.",
            "Debug, bundling và mock API là các ưu tiên chưa tách chấm riêng; cần HR chốt phạm vi ưu tiên.",
        ],
    },
    {
        "id": "vi-data", "title": "Data Analyst Intern (Game Industry)", "years": None,
        "role": "Data Analyst", "location": "Hà Nội",
        "required": ["Statistics", "SQL", "Python", "Google Sheets", "Excel", "Canva"],
        "preferred": [["Power BI", "Tableau", "Looker", "AppScript"], "Game monetization"],
        "concept_quotes": {"Statistics": "xác suất – thống kê", "Game monetization": "Monetization model"},
        "experience_quote": "Có kinh nghiệm làm việc thực tế tại vị trí tương đương",
        "education": (None, ["Phân tích dữ liệu", "Phân tích kinh doanh", "Thống kê", "Toán- Tin", "Khoa học máy tính"],
                      "Sinh viên năm cuối hoặc mới tốt nghiệp các chuyên ngành Phân tích dữ liệu, Phân tích kinh doanh, Thống kê, Toán- Tin, Khoa học máy tính hoặc lĩnh vực liên quan"),
        "languages": [("English", "Giao tiếp tiếng Anh thành thạo", True)],
        "decisions": [
            "Sinh viên năm cuối được chấp nhận: không tự thêm điều kiện đã tốt nghiệp Bachelor hoặc số năm tối thiểu.",
            "MSc/MBA/BA không nêu ngành hoặc năm tốt nghiệp: education chưa xác định, cần duyệt, không tự cho 100 hay 0.",
            "Business Analyst không tự tương đương Data Analyst; kinh nghiệm chung ở CV không đủ kết luận, dùng khoảng điểm.",
            "Bốn BI tools là OR; game monetization là ưu tiên; không suy tiếng Anh từ việc CV viết bằng tiếng Anh.",
            "Điều kiện full-time tại văn phòng, mới tốt nghiệp và gắn bó không nằm trong Fit Score kỹ thuật này.",
        ],
    },
    {
        "id": "vi-qa", "title": "Senior QA (Automation Tester) - Lương Up To 40M", "years": 7,
        "role": "QA/QC", "location": "Hà Nội",
        "required": ["Automation Testing", "Databases", "HTML", "CSS", "JS", ["Jira", "Trello"],
                     "AI-assisted development"],
        "preferred": [],
        "concept_quotes": {
            "Automation Testing": "thế mạnh về automation test", "Databases": "Có khả năng làm việc với CSDL phổ biến",
            "AI-assisted development": "Sử dụng thành thạo các tool AI hỗ trợ phục vụ công việc chuyên môn",
        },
        "experience_quote": "Tối thiểu 7 năm làm QA/QC",
        "education": ("Đại học", ["công nghệ thông tin"],
                      "Tốt nghiệp đại học chuyên ngành công nghệ thông tin hoặc các chuyên ngành khác liên quan"),
        "languages": [("English", "Khả năng đọc hiểu tài liệu bằng tiếng Anh tốt là lợi thế", False)],
        "decisions": [
            "Jira/Trello được đề xuất OR, CSDL là năng lực chung (MySQL là bằng chứng), không coi mọi DB là tương đương nhau.",
            "Ưu tiên >=2 năm Team Lead giữ ở additional_sections, không biến thành minimum bắt buộc hoặc suy từ tổng số năm.",
            "Đề xuất Computer Science/Software Engineering/Software and Systems Engineering thuộc ngành liên quan IT; HR cần chốt.",
            "Diplom — Informatics không có ánh xạ bậc học chắc chắn; education dùng khoảng 0–100.",
            "Manual QA có kinh nghiệm QA nhưng không tự có Automation Testing; chấm hai nhóm riêng.",
        ],
    },
    {
        "id": "en-fullstack", "title": "Full Stack Engineer", "years": None,
        "role": "Full Stack Engineer", "required": ["Git", "OOP", "CI/CD", "Java"],
        "preferred": ["Docker"], "concept_quotes": {}, "experience_quote": "Relevant experience and ability to learn quickly",
        "education": None, "languages": [],
        "decisions": [
            "Cybersecurity là bối cảnh công ty, chưa phải điều kiện kinh nghiệm domain bắt buộc.",
            "CV summary gắn vai trò và số năm được dùng như lời khai, không phải kinh nghiệm đã xác minh; không gán vai trò đó cho từng employment.",
            "Software/Backend Engineer có thể liên quan Full Stack nhưng CV không đủ scope; dùng khoảng 0–100 cho experience.",
            "Junior không tự chuyển thành số năm hoặc bằng cấp; không tự yêu cầu tiếng Anh từ ngôn ngữ tài liệu.",
        ],
    },
    {
        "id": "en-backend", "title": "Backend Engineer", "years": None,
        "role": "Backend Engineer", "required": ["Git", "Docker", "Databases"],
        "preferred": ["Java"], "concept_quotes": {}, "experience_quote": "Relevant experience and ability to learn quickly",
        "education": None, "languages": [],
        "decisions": [
            "Logistics là bối cảnh, không tự thành must-have; Senior không có số năm định lượng.",
            "Software Engineer không tự được gán Backend Engineer; dùng khoảng điểm kinh nghiệm nếu scope chưa rõ.",
            "CV summary là lời khai về role/years, không tạo company, dates hoặc gán title cho ba bullet chung.",
        ],
    },
    {
        "id": "en-data", "title": "Data Analyst", "years": None,
        "role": "Data Analyst", "required": ["A/B Testing", "Excel", "Statistics", "Tableau", "SQL"],
        "preferred": ["Pandas"], "concept_quotes": {}, "experience_quote": "Relevant experience and ability to learn quickly",
        "education": None, "languages": [],
        "decisions": [
            "Healthcare là bối cảnh; Business Analyst có overlap nhưng CV chung chưa đủ chứng minh Data Analyst: experience dùng khoảng điểm.",
            "Không coi Power BI tương đương Tableau, Python tương đương Pandas hoặc nhiều năm tương đương đủ kỹ năng.",
            "Không suy bằng cấp/ngành học bắt buộc khi JD không nêu.",
        ],
    },
    {
        "id": "en-software", "title": "Software Engineer", "years": None,
        "role": "Software Engineer", "required": ["OOP", "Python", "Git", "Unit Testing"],
        "preferred": ["Docker"], "concept_quotes": {}, "experience_quote": "Relevant experience and ability to learn quickly",
        "education": None, "languages": [],
        "decisions": [
            "Travel là bối cảnh, không tự thành điều kiện bắt buộc.",
            "Backend Engineer là vai trò hẹp có liên quan Software Engineer, nhưng CV bullet chung: đề xuất experience 100, cần HR duyệt.",
            "Không suy Unit Testing từ CI/CD, Git từ Gitlab, hoặc Python từ Java.",
        ],
    },
]

# One authored row per source case, in original order; None means genuinely unresolved.
# skill_pairs: requirement -> candidate skill (only positive labels); all others lack evidence.
CASE_SPECS = [
    ({"JavaScript": "JavaScript", "Java": "Java", "Jenkins": "Jenkins", "Docker": "Docker"}, 0, None),
    ({"JavaScript": "JavaScript", "Java": "Java", "Jenkins": "Jenkins", "Docker": "Docker"}, 0, None),
    ({"JavaScript": "JavaScript", "Java": "Java", "Docker": "Docker"}, 0, None),
    ({"Java": "Java", "Jenkins": "Jenkins", "Docker": "Docker"}, 0, None),
    ({"MySQL": "MySQL", "Docker": "Docker"}, 0, None),
    ({"VueJS": "Vue.js", "CI/CD": "CI/CD"}, 100, None),
    ({"VueJS": "Vue.js", "JavaScript": "JavaScript"}, 100, None),
    ({"VueJS": "Vue.js", "CI/CD": "CI/CD"}, 100, None),
    ({"JavaScript": "JavaScript", "CI/CD": "CI/CD"}, 0, None),
    ({"JavaScript": "JavaScript", "CI/CD": "CI/CD"}, 0, None),
    ({"Statistics": "Statistics", "SQL": "SQL", "Python": "Python", "Excel": "Excel", "Tableau": "Tableau"}, None, None),
    ({"Statistics": "Statistics", "SQL": "SQL", "Python": "Python", "Excel": "Excel", "Tableau": "Tableau"}, None, None),
    ({"Statistics": "Statistics", "SQL": "SQL", "Python": "Python", "Excel": "Excel", "Power BI": "Power BI", "Tableau": "Tableau"}, None, None),
    ({"SQL": "SQL", "Python": "Python", "Power BI": "Power BI"}, 100, None),
    ({"Statistics": "Statistics", "SQL": "SQL", "Power BI": "Power BI"}, None, None),
    ({"Automation Testing": "Automation Testing", "JS": "JavaScript", "Jira": "Jira"}, 100, 100),
    ({"Automation Testing": "Automation Testing", "JS": "JavaScript", "Jira": "Jira"}, 82.86, 100),
    ({"Automation Testing": "Automation Testing", "Databases": "MySQL"}, 100, None),
    ({"Jira": "Jira"}, 0, 100),
    ({"JS": "JavaScript"}, 100, 100),
    ({"Git": "Git", "OOP": "OOP", "CI/CD": "CI/CD", "Java": "Java", "Docker": "Docker"}, 100, None),
    ({"Git": "Git", "OOP": "OOP", "CI/CD": "CI/CD", "Java": "Java", "Docker": "Docker"}, 100, None),
    ({"Git": "Git", "OOP": "OOP", "CI/CD": "CI/CD", "Java": "Java", "Docker": "Docker"}, 100, None),
    ({"Git": "Git", "Docker": "Docker"}, None, None),
    ({"OOP": "OOP", "Java": "Java"}, None, None),
    ({"Git": "Git", "Databases": "Databases", "Java": "Java"}, 100, None),
    ({"Git": "Git", "Databases": "Databases", "Java": "Java"}, 100, None),
    ({"Git": "Git", "Databases": "Databases"}, None, None),
    ({"Git": "Git", "Docker": "Docker"}, None, None),
    ({"Git": "Git", "Docker": "Docker"}, None, None),
    ({"A/B Testing": "A/B Testing", "Statistics": "Statistics", "Tableau": "Tableau", "SQL": "SQL", "Pandas": "Pandas"}, 100, None),
    ({"A/B Testing": "A/B Testing", "Excel": "Excel", "Tableau": "Tableau", "SQL": "SQL", "Pandas": "Pandas"}, 100, None),
    ({"A/B Testing": "A/B Testing", "Statistics": "Statistics", "Tableau": "Tableau", "SQL": "SQL"}, 100, None),
    ({"A/B Testing": "A/B Testing", "Excel": "Excel", "SQL": "SQL"}, None, None),
    ({"A/B Testing": "A/B Testing", "Excel": "Excel", "Statistics": "Statistics"}, None, None),
    ({"OOP": "OOP", "Python": "Python", "Git": "Git", "Unit Testing": "Unit Testing", "Docker": "Docker"}, 100, None),
    ({"OOP": "OOP", "Python": "Python", "Unit Testing": "Unit Testing", "Docker": "Docker"}, 100, None),
    ({"OOP": "OOP", "Python": "Python"}, 100, None),
    ({"OOP": "OOP", "Unit Testing": "Unit Testing"}, 100, None),
    ({"Python": "Python", "Docker": "Docker"}, 100, None),
]

EXTRA_SKILLS = {
    "vi-qa-r00278-match": {"Automation Testing": "Drove the test automation effort"},
    "vi-qa-r00962-match": {"Automation Testing": "Designed and maintained automated regression suites"},
    "vi-qa-r00834-hard-neighbor": {"Automation Testing": "Leads the automation strategy"},
}
DEGREES = {"BA": "Bachelor of Arts", "BSc": "Bachelor of Science", "MSc": "Master of Science", "MBA": "Master of Business Administration"}


class CaseAnnotation(BaseModel):
    """Curated answers supplied independently of product outputs."""

    skill_pairs: dict[str, str]
    experience: float | None
    education: float | None
    extra_skills: dict[str, str] = Field(default_factory=dict)


def _header(text: str, prefixes: tuple[str, ...]) -> str | None:
    return next((line.split(":", 1)[1].strip() for line in text.splitlines()
                 if any(line.startswith(prefix + ":") for prefix in prefixes)), None)


def _evidence(quote: str, section: str) -> list[SourceEvidence]:
    return [SourceEvidence(text=quote, section=section)]


def _cv_skills(text: str, extra: dict[str, str]) -> list[CVSkill]:
    line = _header(text, ("Skills", "Kỹ năng"))
    if line is None:
        raise ValueError("Source CV lacks its expected skill header")
    values: dict[str, CVSkill] = {}
    for token in re.split(r",\s*(?![^()]*\))", line):
        name = token.split("(", 1)[0].strip()
        values.setdefault(name.casefold(), CVSkill(name=name, evidence=_evidence(token, "skills")))
        for part in re.findall(r"\(([^()]*)\)", token):
            for child in part.split(","):
                name = child.strip()
                values.setdefault(name.casefold(), CVSkill(name=name, evidence=_evidence(token, "skills")))
    for name, quote in extra.items():
        values[name.casefold()] = CVSkill(name=name, evidence=_evidence(quote, "experience"))
    return list(values.values())


def _cv_sections(text: str) -> tuple[list[WorkExperience], list[Education]]:
    work, education = [], []
    section = ""
    for line in text.splitlines():
        if line in {"Kinh nghiệm:", "Experience:"}:
            section = "work"
        elif line == "Học vấn:":
            section = "education"
        elif line.startswith("Education:"):
            degree = line.split(":", 1)[1].strip()
            education.append(Education(degree=DEGREES.get(degree, degree), evidence=_evidence(line, "education")))
        elif line.startswith("- "):
            value = line[2:]
            if section == "work":
                work.append(WorkExperience(description=value, evidence=_evidence(value, "experience")))
            elif section == "education":
                parts = value.split(" — ", 1)
                education.append(Education(degree=parts[0], field_of_study=parts[1] if len(parts) > 1 else None,
                                           evidence=_evidence(value, "education")))
    return work, education


def _structured_cv(text: str, annotation: CaseAnnotation) -> StructuredCV:
    work, education = _cv_sections(text)
    years = _header(text, ("Years of experience", "Số năm kinh nghiệm"))
    sections = []
    for title, prefixes in (("declared_role", ("Role", "Vị trí ứng tuyển")),
                            ("seniority", ("Seniority",)), ("industry", ("Industry",))):
        value = _header(text, prefixes)
        if value:
            sections.append(AdditionalSection(title=title, content=value))
    return StructuredCV(
        professional_summary=_header(text, ("Summary", "Tóm tắt")),
        total_experience_years=float(years) if years else None,
        skills=_cv_skills(text, annotation.extra_skills), work_experience=work,
        education=education, additional_sections=sections,
    )


def _groups(spec: dict) -> list[SkillGroup]:
    return [SkillGroup(name=" / ".join(item) if isinstance(item, list) else item,
                       alternatives=item if isinstance(item, list) else [item], required=required)
            for required, key in ((True, "required"), (False, "preferred")) for item in spec[key]]


def _requirements(spec: dict, required: bool) -> list[SkillRequirement]:
    return [SkillRequirement(name=name, evidence=_evidence(spec["concept_quotes"].get(name, name), "requirements"))
            for group in _groups(spec) if group.required == required for name in group.alternatives]


def _structured_jd(text: str, spec: dict) -> JDReference:
    education = spec["education"]
    structured = StructuredJD(
        job_title=spec["title"], location=spec.get("location"),
        seniority_level=_header(text, ("Seniority",)),
        employment_type=_header(text, ("Loại công việc",)),
        summary=_header(text, ("Description",)),
        responsibilities=[line[2:] for line in text.splitlines() if line.startswith("- ")][:3],
        required_skills=_requirements(spec, True), preferred_skills=_requirements(spec, False),
        experience_requirements=[ExperienceRequirement(
            minimum_years_relevant=spec["years"], relevant_roles=[spec["role"]],
            evidence=_evidence(spec["experience_quote"], "requirements"),
        )],
        education_requirements=[EducationRequirement(minimum_level=education[0], fields_of_study=education[1],
                                                      evidence=_evidence(education[2], "requirements"))] if education else [],
        language_requirements=[LanguageRequirement(name=name, proficiency=quote, required=required,
                                                    evidence=_evidence(quote, "requirements"))
                               for name, quote, required in spec["languages"]],
        additional_sections=[AdditionalSection(title="source_description", content=text.split("Yêu cầu ứng viên:")[0])]
        if "Yêu cầu ứng viên:" in text else [],
    )
    if spec["id"] == "vi-qa":
        structured.additional_sections.append(AdditionalSection(
            title="preferred_lead_experience", content="ưu tiên có ít nhất 2 năm kinh nghiệm ở vị trí Team Lead hoặc quản lý nhóm"))
    return JDReference(jd_sha256=hashlib.sha256(text.encode()).hexdigest(), structured_jd=structured,
                       skill_groups=_groups(spec), decisions_to_review=spec["decisions"])


def _skill_answers(cv: StructuredCV, jd: JDReference, pairs: dict[str, str]) -> list[SkillExpectation]:
    candidates = {item.name: item for item in cv.skills}
    labels = []
    for group in jd.skill_groups:
        for name in group.alternatives:
            candidate = candidates[pairs[name]] if name in pairs else None
            method = "none" if candidate is None else "alias" if (name, candidate.name) in REFERENCE_ALIASES else "exact"
            if candidate and (name, candidate.name) == ("Databases", "MySQL"):
                method = "documented"
            labels.append(SkillExpectation(
                requirement=name, required=group.required, candidate_skill=candidate.name if candidate else None,
                method=method, similarity={"none": 0, "alias": 0.96, "exact": 1, "documented": 1}[method],
                cv_quotes=[item.text for item in candidate.evidence] if candidate else [],
                reason=("Có lời khai/bằng chứng trong CV; alias chỉ dùng cặp được duyệt trong rubric."
                        if candidate else "Không có bằng chứng đáp ứng trong văn bản CV; không kết luận ứng viên không có năng lực."),
            ))
    if set(pairs) - {label.requirement for label in labels}:
        raise ValueError("Authored pairing names a skill not required by this JD")
    return labels


def _criterion(
    key_score: tuple[str, float | None], reason: str, quotes: tuple[list[str], list[str]],
) -> CriterionExpectation:
    key, score = key_score
    return CriterionExpectation(
        key=key, score=score, minimum=score if score is not None else 0,
        maximum=score if score is not None else 100, reason=reason,
        cv_quotes=quotes[0], jd_quotes=quotes[1],
    )


def _skill_criteria(jd: JDReference, labels: list[SkillExpectation]) -> list[CriterionExpectation]:
    from benchmark.reference import skill_group_score

    results = []
    for required, key in ((True, "required_skills"), (False, "preferred_projects")):
        groups = [group for group in jd.skill_groups if group.required == required]
        if not groups:
            continue
        requirements = jd.structured_jd.required_skills if required else jd.structured_jd.preferred_skills
        results.append(_criterion((key, skill_group_score(groups, labels)),
                                  "Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án.",
                                  ([quote for label in labels if label.required == required for quote in label.cv_quotes],
                                   [item.evidence[0].text for item in requirements])))
    return results


def _other_criteria(context: tuple[str, StructuredCV, dict], annotation: CaseAnnotation) -> list[CriterionExpectation]:
    _, cv, spec = context
    experience_quotes = [cv.professional_summary] if cv.professional_summary else []
    experience_quotes += [item.evidence[0].text for item in cv.work_experience]
    results = [_criterion(("relevant_experience", annotation.experience),
                          "Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; "
                          "không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. "
                          "Scope không đủ rõ: unknown 0–100, không tự gán employment title.",
                          (experience_quotes, [spec["experience_quote"]]))]
    if spec["education"]:
        results.append(_criterion(("education", annotation.education),
                                  "QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. "
                                  "Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA.",
                                  ([item.evidence[0].text for item in cv.education], [spec["education"][2]])))
    required_languages = [quote for _, quote, required in spec["languages"] if required]
    if required_languages:
        results.append(_criterion(("certifications", 0), "CV không khai ngoại ngữ/chứng chỉ tương ứng: không có tín dụng; "
                                  "ngôn ngữ viết CV không chứng minh English fluent.", ([], required_languages)))
    return results


def _case_reference(case: dict, spec: dict, annotation: CaseAnnotation) -> CaseReference:
    jd = _structured_jd(case["jd_text"], spec)
    cv = _structured_cv(case["cv_text"], annotation)
    labels = _skill_answers(cv, jd, annotation.skill_pairs)
    criteria = _skill_criteria(jd, labels) + _other_criteria((case["cv_text"], cv, spec), annotation)
    return CaseReference(
        jd_id=spec["id"], cv_sha256=hashlib.sha256(case["cv_text"].encode()).hexdigest(),
        structured_cv=cv, skill_expectations=labels, criterion_expectations=criteria,
        expected_score=expected_score(criteria, MatchWeights()),
        legacy_expected_relevant=case.get("expected_relevant"),
        notes=["Đề xuất do AI hỗ trợ biên soạn từ nguồn, chưa được HR/người dùng duyệt.",
               "Mọi trường thiếu để null/[]; không tạo tên, công ty, ngày hoặc năm kinh nghiệm từng skill.",
               "Fit Score là tham chiếu kỹ thuật theo rubric v2; không phải quyết định tuyển dụng hoặc output thực tế.",
               "Skills và work descriptions có evidence; role ở header chỉ giữ trong additional_sections, không gán vào employment."]
    )


def _metadata() -> ReferenceMetadata:
    return ReferenceMetadata(
        rubric_version="mvp40-documentary-reference-v2", created_on="2026-10-15",
        author="AI-assisted proposal; awaiting human approval", source_dataset="benchmark/datasets/mvp40_8jd_40cv.json",
        source_sha256=SOURCE_SHA256, production_scoring_version="hybrid-fit-v13-language-test-certificates",
        policy=[
            "Giữ nguyên 40 ID và raw texts; không lấy đáp án từ kết quả benchmark hay production scorer.",
            "Weights: required .40, experience .25, education .10, preferred .10, credentials .15; bỏ nhóm không áp dụng và normalize.",
            "Skill: exact 1, alias đã liệt kê .96, documented generic concept 1, không có evidence 0; không tự đoán điểm cosine.",
            "Alias đề xuất: VueJS↔Vue.js; JS↔JavaScript. MySQL chứng minh generic Databases, KHÔNG tương đương mọi database cụ thể.",
            "Một skill CV chỉ đáp ứng một requirement; OR là một unit với max credit; các nhóm tách biệt là AND.",
            "Unknown là khoảng [0,100] của criterion, total là khoảng weighted; không dùng midpoint, không dùng unknown làm zero truth.",
            "Tiêu chí >=80 match, >=50 warn, còn lại err; unknown không phải err. Threshold70 chỉ nhãn technical relevance.",
            "Expected relevance=null khi khoảng total băng qua threshold; người dùng phải duyệt trước khi dùng làm golden.",
        ],
        limitations=[
            "Tất cả JD và CV answers chưa được con người duyệt. Không phải golden dataset đã phê duyệt.",
            "8 JD ×5 cases, 37 nguồn CV với 3 cặp đổi layout; dữ liệu tổng hợp/biên tập lại, không đại diện tuyển dụng thực.",
            "Schema production không biểu diễn OR native; structured JD liệt kê atomic alternatives, skill_groups giữ đúng semantics tham chiếu.",
            "Rubric OR và role summary có thể khác engine hiện tại. Sai lệch cần xem là policy gap hoặc parser/matcher gap, không ép sửa nhãn theo output.",
            "Chỉ reference văn bản/structured matching. Không chứng minh chất lượng OCR, PDF/DOCX, upload, DB/UI, security hay HR hiring outcomes.",
            "Không dự đoán embedding similarity của non-exact pairs. Tolerance2 là đề xuất, không hiệu chỉnh theo kết quả live.",
            "Các ưu tiên/gate không định lượng còn được lưu trong nguồn và decisions_to_review, chưa phải bộ rubric HR đầy đủ.",
        ],
    )


def build_dataset() -> dict:
    """Mechanically expand the authored rows, preserving v1 sources and legacy labels."""
    source_bytes = SOURCE.read_bytes()
    if hashlib.sha256(source_bytes).hexdigest() != SOURCE_SHA256:
        raise ValueError("Original MVP40 changed; review source provenance before rebuilding")
    source = json.loads(source_bytes)
    if len(source["cases"]) != len(CASE_SPECS):
        raise ValueError("Authored annotations do not cover the source corpus")
    result = {"name": "mvp40-8jd-40cv-v2-reference-proposal", "label_status": "provisional",
              "threshold": source["threshold"], "weights": MatchWeights().model_dump(),
              "reference_metadata": _metadata().model_dump(mode="json"), "reference_jds": {}, "cases": []}
    for index, (case, row) in enumerate(zip(source["cases"], CASE_SPECS, strict=True)):
        spec = JD_SPECS[index // 5]
        annotation = CaseAnnotation(skill_pairs=row[0], experience=row[1], education=row[2],
                                    extra_skills=EXTRA_SKILLS.get(case["id"], {}))
        reference = _case_reference(case, spec, annotation)
        result["reference_jds"][spec["id"]] = _structured_jd(case["jd_text"], spec).model_dump(mode="json")
        result["cases"].append({
            **case, "expected_relevant": technical_label(reference.expected_score, source["threshold"]),
            "expected_skill_matches": {item.requirement: item.method != "none" for item in reference.skill_expectations},
            "expected_criterion_states": {item.key: score_state(item.score) for item in reference.criterion_expectations
                                          if item.score is not None},
            "reference": reference.model_dump(mode="json"),
        })
    return result


def review_packet(dataset: dict) -> str:
    """Render human review material with scores, all sources and per-skill evidence."""
    lines = ["# MVP40 v2 — phiếu duyệt đáp án tham chiếu", "",
             "**Trạng thái: PROVISIONAL. Tất cả đáp án là đề xuất AI-assisted, chưa phải golden đã duyệt.**", "",
             "Không có kết quả chạy thật trong file này. Đừng sửa đáp án để khớp output hệ thống.", "",
             "Xem MVP40_V2.md để chốt policy, sửa đáp án và khai báo người duyệt.", ""]
    for jd_id, value in dataset["reference_jds"].items():
        cases = [case for case in dataset["cases"] if case["reference"]["jd_id"] == jd_id]
        lines += [f"## {jd_id} — {value['structured_jd']['job_title']}", "", "### Quyết định cần duyệt", ""]
        lines += [f"- [ ] {note}" for note in value["decisions_to_review"]]
        lines += ["", "### JD gốc", "", cases[0]["jd_text"], "", "### Các yêu cầu chấm điểm", ""]
        lines += [f"- {'Bắt buộc' if group['required'] else 'Ưu tiên'}: {' OR '.join(group['alternatives'])}"
                  for group in value["skill_groups"]]
        for case in cases:
            lines.extend(_case_packet(case))
    return "\n".join(lines) + "\n"


def _case_packet(case: dict) -> list[str]:
    reference = case["reference"]
    expected = reference["expected_score"]
    score = str(expected["fit_score"]) if expected["fit_score"] is not None else f"[{expected['minimum']}, {expected['maximum']}] (chưa chốt)"
    lines = ["", f"### {case['id']}", "", f"Điểm kỳ vọng đề xuất: **{score}**; tolerance: ±{expected['tolerance']}.",
             f"Nhãn technical relevance cũ: {reference['legacy_expected_relevant']}; đề xuất mới: {case['expected_relevant']}.",
             "", "| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |", "| --- | --- | --- | --- |"]
    for item in reference["criterion_expectations"]:
        value = item["score"] if item["score"] is not None else "unknown [0,100]"
        lines.append(f"| {item['key']} | {value} | {expected['normalized_weights'][item['key']]:.4f} | {item['reason']} |")
    lines += ["", "| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |", "| --- | --- | --- | --- | --- |"]
    for item in reference["skill_expectations"]:
        quote = " / ".join(item["cv_quotes"]).replace("|", "\\|")
        lines.append(f"| {item['requirement']} | {'required' if item['required'] else 'preferred'} | {item['method']} | {item['candidate_skill'] or '—'} | {quote or 'Không có bằng chứng'} |")
    lines += ["", "CV gốc:", "", case["cv_text"], "", "- [ ] Đã duyệt structured_cv, pairing, criterion và tổng điểm.",
              "- Người duyệt: …; ngày: …; ghi chú/chỉnh sửa: …", ""]
    return lines


def main() -> None:
    """Validate offline by default; create new artifacts only with --write-new."""
    from benchmark.run_benchmark import Dataset

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-new", action="store_true", help="Create v2 artifacts; refuse to overwrite existing files")
    args = parser.parse_args()
    value = build_dataset()
    dataset = Dataset.model_validate(value)
    if args.write_new:
        if OUTPUT.exists() or REVIEW.exists():
            parser.error("V2 output already exists; preserve human review edits instead of overwriting")
        OUTPUT.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        REVIEW.write_text(review_packet(value), encoding="utf-8")
    points = sum(case.reference.expected_score.fit_score is not None for case in dataset.cases)
    print(f"Validated {len(dataset.cases)} reference cases / {len(dataset.reference_jds)} JDs; "
          f"{points} point scores, {len(dataset.cases) - points} intervals. No AI calls; all pending human review.")


if __name__ == "__main__":
    main()
