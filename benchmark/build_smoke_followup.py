"""Author a separate three-pair smoke proposal; never call product parsers, scorers or AI."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Any

from benchmark.reference import (
    CaseReference,
    CriterionExpectation,
    JDReference,
    ReferenceMetadata,
    SkillExpectation,
    SkillGroup,
    criterion_states,
    expected_score,
    score_state,
    skill_group_score,
    technical_label,
)
from benchmark.run_benchmark import Dataset
from src.models.common import SourceEvidence
from src.models.cv import CVSkill, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.models.matching import MatchWeights

OUTPUT = Path("benchmark/datasets/matching_followup_smoke_20261016.json")
SOURCE = Path(__file__)
WEIGHTS = MatchWeights()
JD_SPECS = {
    "vi-followup-backend": {
        "title": "Backend Platform Engineer", "language": "vi",
        "required": ["Python", "FastAPI", "PostgreSQL", "MySQL", "CI/CD", "Jenkins", "Docker"],
        "preferred": ["Terraform"], "role": "Backend Engineer", "domains": [],
        "experience": "Ít nhất 3 năm kinh nghiệm làm việc toàn thời gian ở vai trò Backend Engineer.",
        "education": "Bachelor of Computer Science.", "certificate": "CKA còn hiệu lực.",
        "description": "Phát triển API phục vụ quản lý đơn hàng, tối ưu truy vấn và triển khai dịch vụ nội bộ.",
    },
    "en-followup-ai": {
        "title": "AI Engineer - Knowledge Applications", "language": "en",
        "required": ["Python", ["FastAPI", "Flask"], "PostgreSQL", "RAG", "LLM", "Docker"],
        "preferred": ["MLflow"], "role": "AI Engineer", "domains": ["LLM applications", "RAG systems"],
        "experience": "At least 3 years of full-time professional experience as an AI Engineer building LLM applications and RAG systems.",
        "education": "Bachelor of Computer Science.", "certificate": "A current CKA certification is required.",
        "description": "Build grounded document-search assistants, evaluate retrieval quality and maintain reliable APIs.",
    },
}
CV_SPECS = [
    {
        "id": "vi-followup-backend-match", "jd_id": "vi-followup-backend", "name": "NGUYEN QUANG HAI",
        "role": "Backend Engineer", "start": "2020-01", "end": "2025-01", "years": 5,
        "skill_line": "Kỹ năng: Python, FastAPI, PostgreSQL, MySQL, CI/CD (GitLab, Jenkins), Docker, Terraform.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "MySQL", "CI/CD", "GitLab", "Jenkins", "Docker", "Terraform"],
        "responsibilities": ["Backend Engineer làm việc toàn thời gian, xây dựng API quản lý đơn hàng.",
                             "Tối ưu truy vấn PostgreSQL và MySQL; kiểm thử API bằng Python và FastAPI.",
                             "Triển khai Docker bằng CI/CD (GitLab, Jenkins); quản lý hạ tầng bằng Terraform."],
        "certificate": "CKA", "certificate_quote": "CKA | CNCF | issued 2025-01 | expires 2028-01",
        "supported_experience": True,
    },
    {
        "id": "en-followup-ai-match", "jd_id": "en-followup-ai", "name": "TRAN MINH KHOA",
        "role": "AI Engineer", "start": "2020-01", "end": "2025-01", "years": 5,
        "skill_line": "Technical skills: Python, Flask, PostgreSQL, RAG, LLM, Docker, MLflow.",
        "skills": ["Python", "Flask", "PostgreSQL", "RAG", "LLM", "Docker", "MLflow"],
        "responsibilities": ["Full-time AI Engineer building LLM applications and RAG systems for enterprise search.",
                             "Implemented retrieval evaluation and grounded answer checks for RAG systems.",
                             "Served Python and Flask APIs with PostgreSQL and Docker; tracked experiments in MLflow."],
        "certificate": "CKA", "certificate_quote": "CKA | CNCF | issued 2025-01 | expires 2028-01",
        "supported_experience": True,
    },
    {
        "id": "en-followup-ai-mismatch", "jd_id": "en-followup-ai", "name": "LE QUOC NAM",
        "role": "Backend Engineer", "start": "2021-01", "end": "2025-01", "years": 4,
        "skill_line": "Technical skills: Python, FastAPI, PostgreSQL, Docker, SQL, Git.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "SQL", "Git"],
        "responsibilities": ["Full-time Backend Engineer building order-management REST APIs.",
                             "Designed PostgreSQL schemas, SQL queries and automated Python tests.",
                             "Deployed FastAPI services with Docker and maintained service monitoring."],
        "certificate": "AWS Certified Developer - Associate",
        "certificate_quote": "AWS Certified Developer - Associate | AWS | issued 2025-01 | expires 2028-01",
        "supported_experience": False,
    },
]


def _group_name(value: str | list[str]) -> str:
    """Keep the authored AND units separate and label an explicit OR as one unit."""
    return value if isinstance(value, str) else " / ".join(value)


def _jd_source(spec: dict[str, Any]) -> str:
    """Render new source text from authored requirements, not from model outputs."""
    headings = ("Kỹ năng bắt buộc", "Kinh nghiệm bắt buộc", "Học vấn bắt buộc", "Chứng chỉ bắt buộc", "Kỹ năng ưu tiên")
    if spec["language"] == "en":
        headings = ("Required skills", "Experience requirements", "Education requirements", "Required certifications", "Preferred skills")
    lines = ["JOB DESCRIPTION", spec["title"], spec["description"], headings[0] + ":"]
    lines += ["- " + _group_name(item) for item in spec["required"]]
    for heading, value in zip(headings[1:4], (spec["experience"], spec["education"], spec["certificate"]), strict=True):
        lines += [heading + ":", "- " + value]
    return "\n".join([*lines, headings[4] + ":", *["- " + item for item in spec["preferred"]]])


def _cv_source(spec: dict[str, Any]) -> str:
    """Render complete fictional CVs; no real contact data or uploaded document is used."""
    return "\n".join([
        "CURRICULUM VITAE", spec["name"], "Professional summary:",
        f"{spec['role']} with {spec['years']} years of professional experience.", spec["skill_line"],
        "Work experience:", spec["role"] + " | Meridian Software", spec["start"] + " - " + spec["end"],
        *["- " + line for line in spec["responsibilities"]],
        "Education:", "Bachelor of Computer Science | City Institute of Technology | 2015-09 - 2019-06",
        "Certifications:", spec["certificate_quote"],
    ])


def _evidence(text: str, section: str) -> list[SourceEvidence]:
    """Attach exact authored source text without searching provider outputs."""
    return [SourceEvidence(text=text, section=section)]


def _jd_reference(spec: dict[str, Any]) -> JDReference:
    """Freeze the proposed parse and explicit OR grouping independently of the app parser."""
    groups = [SkillGroup(name=_group_name(value), alternatives=[value] if isinstance(value, str) else value,
                         required=required) for required, values in ((True, spec["required"]), (False, spec["preferred"]))
              for value in values]
    requirements = [SkillRequirement(name=group.name, alternatives=group.alternatives if len(group.alternatives) > 1 else [],
                                    evidence=_evidence(group.name, "skills")) for group in groups]
    jd = StructuredJD(job_title=spec["title"],
        required_skills=[item for item, group in zip(requirements, groups, strict=True) if group.required],
        preferred_skills=[item for item, group in zip(requirements, groups, strict=True) if not group.required],
        experience_requirements=[{"minimum_years_relevant": 3, "relevant_roles": [spec["role"]],
                                  "relevant_domains": spec["domains"], "evidence": _evidence(spec["experience"], "experience")}],
        education_requirements=[{"minimum_level": "Bachelor", "fields_of_study": ["Computer Science"],
                                 "evidence": _evidence(spec["education"], "education")}],
        certification_requirements=[{"name": "CKA", "evidence": _evidence(spec["certificate"], "certifications")}])
    return JDReference(jd_sha256=hashlib.sha256(_jd_source(spec).encode()).hexdigest(), structured_jd=jd,
        skill_groups=groups, decisions_to_review=[
            "Mỗi dòng required là một unit; PostgreSQL và MySQL là AND; FastAPI / Flask là một nhóm OR nếu có.",
            "Giữ năm nhóm mặc định 40/25/10/10/15; nhóm kinh nghiệm chỉ xét công việc đúng phạm vi JD.",
            "CKA là chứng chỉ bắt buộc riêng, không thay bằng AWS Certified Developer; không chấm hành vi từ CV."])


def _cv_reference(spec: dict[str, Any]) -> StructuredCV:
    """Author CV facts directly; do not infer specialty tenure from total years."""
    return StructuredCV(personal_info={"full_name": spec["name"]}, total_experience_years=spec["years"],
        skills=[CVSkill(name=name, evidence_status="supported", evidence=_evidence(spec["skill_line"], "skills"))
                for name in spec["skills"]],
        work_experience=[{"position": spec["role"], "company": "Meridian Software", "start_date": spec["start"],
            "end_date": spec["end"], "responsibilities": spec["responsibilities"], "technologies": spec["skills"],
            "evidence": [SourceEvidence(text=line, section="work_experience") for line in
                         [spec["role"] + " | Meridian Software", spec["start"] + " - " + spec["end"], *spec["responsibilities"]]]}],
        education=[{"degree": "Bachelor", "field_of_study": "Computer Science", "institution": "City Institute of Technology",
                    "evidence": _evidence("Bachelor of Computer Science | City Institute of Technology | 2015-09 - 2019-06", "education")}],
        certifications=[{"name": spec["certificate"], "issued_date": "2025-01", "expiration_date": "2028-01",
                         "evidence": _evidence(spec["certificate_quote"], "certifications")}])


def _skill_answers(cv: StructuredCV, jd: JDReference) -> list[SkillExpectation]:
    """Declare exact literal matches; different tools are not automatically equivalent."""
    skills = {item.name: item for item in cv.skills}
    return [SkillExpectation(requirement=name, required=group.required,
        candidate_skill=name if name in skills else None, method="exact" if name in skills else "none",
        similarity=1 if name in skills else 0,
        cv_quotes=[quote.text for quote in skills[name].evidence] if name in skills else [],
        reason="Có khai báo nguyên văn trong CV." if name in skills else "Chưa có bằng chứng trong CV, không suy năng lực từ công cụ khác.")
        for group in jd.skill_groups for name in group.alternatives]


def _criterion(value: tuple[str, float | None], reason: str, sources: tuple[list[str], list[str]]) -> CriterionExpectation:
    """Keep unverified experience as an interval rather than a fabricated point score."""
    key, score = value
    return CriterionExpectation(key=key, score=score, state=score_state(score), minimum=0 if score is None else score,
        maximum=100 if score is None else score, reason=reason, cv_quotes=sources[0], jd_quotes=sources[1])


def _criteria(spec: dict[str, Any], jd: JDReference, labels: list[SkillExpectation]) -> list[CriterionExpectation]:
    """Sum independent authored skill judgments and manually declared non-skill policies."""
    source = JD_SPECS[spec["jd_id"]]
    results = [_criterion((key, skill_group_score([group for group in jd.skill_groups if group.required == required], labels, 1)),
        "Mỗi yêu cầu một unit; OR lấy phương án tốt nhất, không cộng các lựa chọn.",
        ([spec["skill_line"]], [group.name for group in jd.skill_groups if group.required == required]))
        for required, key in ((True, "required_skills"), (False, "preferred_projects"))]
    results.append(_criterion(("relevant_experience", 100 if spec["supported_experience"] else None),
        "Timeline 2020-01–2025-01 chứng minh 5 năm đúng vai trò/phạm vi JD." if spec["supported_experience"] else
        "Có 4 năm Backend nhưng chưa chứng minh 3 năm AI/LLM/RAG; giữ khoảng [0,100] cho phần chưa xác minh, không coi thiếu bằng chứng là 0 năm.",
        (spec["responsibilities"] + [spec["start"] + " - " + spec["end"]], [source["experience"]])))
    results.append(_criterion(("education", 100), "Bachelor và Computer Science nằm trên cùng một bằng cấp.",
        (["Bachelor of Computer Science | City Institute of Technology | 2015-09 - 2019-06"], [source["education"]])))
    results.append(_criterion(("certifications", 100 if spec["certificate"] == "CKA" else 0),
        "CKA còn hiệu lực." if spec["certificate"] == "CKA" else "AWS Developer không thay thế chứng chỉ CKA mà JD yêu cầu.",
        ([spec["certificate_quote"]], [source["certificate"]])))
    return results


def _case(spec: dict[str, Any], jd: JDReference) -> dict[str, Any]:
    """Keep reference answers separate from the CV/JD input sent by the existing runner."""
    cv = _cv_reference(spec)
    labels = _skill_answers(cv, jd)
    criteria = _criteria(spec, jd, labels)
    reference = CaseReference(jd_id=spec["jd_id"], cv_sha256=hashlib.sha256(_cv_source(spec).encode()).hexdigest(),
        structured_cv=cv, skill_expectations=labels, criterion_expectations=criteria,
        expected_score=expected_score(criteria, WEIGHTS), notes=[
            "Đáp án đề xuất trước khi chạy, chưa được con người duyệt; không dùng output app để tạo đáp án.",
            "Không chấm độ ổn định từ một lượt; không kiểm thử upload, extraction, DB, UI hoặc injection trong bộ text này.",
            "State unknown được đánh giá riêng; khoảng điểm không bị thay bằng midpoint và không tính như điểm cố định trong MAE."])
    answers = {item.requirement: item.method != "none" for item in labels}
    return {"id": spec["id"], "jd_text": _jd_source(JD_SPECS[spec["jd_id"]]), "cv_text": _cv_source(spec),
        "expected_relevant": technical_label(reference.expected_score, 70),
        "expected_skill_matches": {group.name: any(answers[name] for name in group.alternatives) for group in jd.skill_groups},
        "expected_criterion_states": criterion_states(criteria),
        "reference": reference.model_dump(mode="json")}


def build_dataset() -> Dataset:
    """Build and schema-check a wholly new, pending-review dataset without invoking AI."""
    references = {key: _jd_reference(spec) for key, spec in JD_SPECS.items()}
    metadata = ReferenceMetadata(rubric_version="mvp40-five-group-v3", created_on="2026-10-16",
        author="AI-assisted proposal; human review pending", source_dataset="benchmark/build_smoke_followup.py",
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(), production_scoring_version="hybrid-fit-v19-grounded-related-tenure",
        policy=["Năm nhóm 40/25/10/10/15; threshold 70; tolerance ±2 cho point scores.",
                "State độc lập khỏi score: 0 điểm ghi nhận có thể unknown nếu thiếu bằng chứng; err nếu đã đối chiếu không đáp ứng.",
                "AND/OR và bằng chứng được khai báo trước chạy; unknown là khoảng điểm, không tự chốt golden.",
                "Không suy Backend/Python/Docker thành kinh nghiệm AI/LLM/RAG; không dùng alias không được duyệt."],
        limitations=["Nguồn hoàn toàn hư cấu, ba cặp và hai JD; không đại diện toàn bộ thị trường tuyển dụng.",
                     "Chỉ text → parse → matching → nhận xét; không đo đọc file nhiều cột/text box.",
                     "Một repetition không đo độ ổn định; unknown experience cần human review riêng."])
    return Dataset(name="matching-followup-smoke-20261016-five-group-v19", weights=WEIGHTS,
        reference_metadata=metadata, reference_jds=references,
        cases=[_case(spec, references[spec["jd_id"]]) for spec in CV_SPECS])


def main() -> None:
    """Validate only by default; --write-new never overwrites existing review material."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-new", action="store_true")
    args = parser.parse_args()
    dataset = build_dataset()
    if args.write_new:
        if OUTPUT.exists():
            raise SystemExit("Dataset already exists; no reviewed answers were overwritten")
        OUTPUT.write_text(dataset.model_dump_json(indent=2) + "\n", encoding="utf-8")
    for case in dataset.cases:
        target = case.reference.expected_score
        print(f"{case.id}: expected={target.fit_score}, interval=[{target.minimum}, {target.maximum}], relevant={case.expected_relevant}")
    print(f"Validated {len(dataset.cases)} pairs / {len(dataset.reference_jds)} JDs; provisional, no API calls.")


if __name__ == "__main__":
    main()
