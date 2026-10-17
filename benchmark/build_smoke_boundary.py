"""Author independent boundary-case smoke inputs and pending-review references; no AI calls."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Any

from benchmark.build_smoke_followup import _criterion, _evidence, _group_name, _skill_answers
from benchmark.reference import (
    CaseReference,
    CriterionExpectation,
    JDReference,
    ReferenceMetadata,
    SkillGroup,
    criterion_states,
    expected_score,
    skill_group_score,
    technical_label,
)
from benchmark.run_benchmark import Dataset
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchWeights

OUTPUT = Path("benchmark/datasets/matching_boundary_smoke_20261016.json")
SOURCE = Path(__file__)
WEIGHTS = MatchWeights()
EDUCATION = "Bachelor of Computer Science | Riverside Institute | 2014-09 - 2018-06"
JD_SPECS = {
    "vi-boundary-data": {
        "title": "Data Engineer - Analytics Platform", "role": "Data Engineer", "years": 6,
        "required": ["Python", "SQL", "PostgreSQL", "Apache Airflow", "Docker"],
        "preferred": ["Apache Spark", "dbt"],
        "certificate": "AWS Certified Solutions Architect - Associate",
        "certificate_quote": "Chứng chỉ AWS Certified Solutions Architect - Associate còn hiệu lực.",
        "experience": "Ít nhất 6 năm kinh nghiệm làm Data Engineer; thời gian công việc trùng nhau chỉ tính một lần.",
        "description": "Xây dựng nền tảng phân tích bán lẻ, pipeline dữ liệu và kiểm soát chất lượng dữ liệu.",
    },
    "en-boundary-devops": {
        "title": "DevOps Engineer - Release Infrastructure", "role": "DevOps Engineer", "years": 4,
        "required": ["Kubernetes", "Docker", "Terraform", "AWS", ["GitHub Actions", "Jenkins"], "Prometheus"],
        "preferred": ["Ansible", "Grafana"], "certificate": "CKS",
        "certificate_quote": "A current CKS certification is required; CKA or CKAD is not a substitute.",
        "experience": "At least 4 years of professional experience as a DevOps Engineer.",
        "description": "Maintain deployment infrastructure, release automation and production observability.",
    },
}
CV_SPECS = [
    {
        "id": "vi-boundary-data-overlap", "jd_id": "vi-boundary-data", "name": "HOANG MINH DUC",
        "summary": "Data Engineer xây dựng pipeline dữ liệu và nền tảng báo cáo cho doanh nghiệp bán lẻ.",
        "skill_line": "Kỹ năng: Python, SQL, PostgreSQL, Apache Airflow, Docker, Apache Spark, dbt.",
        "skills": ["Python", "SQL", "PostgreSQL", "Apache Airflow", "Docker", "Apache Spark", "dbt"],
        "jobs": [
            ("Data Engineer", "Harbor Analytics", "01/2019", "01/2022", [
                "Data Engineer phát triển pipeline bằng Python, SQL và Apache Airflow.",
                "Xây dựng bảng phân tích PostgreSQL; vận hành Docker và kiểm thử dữ liệu bằng dbt."]),
            ("Data Engineer", "Orion Data Services", "01/2021", "01/2025", [
                "Data Engineer phát triển xử lý dữ liệu bằng Apache Spark.",
                "Tối ưu pipeline Python và kiểm soát chất lượng dữ liệu bằng dbt."]),
        ],
        "certificate": "AWS Certified Solutions Architect - Associate", "issued": "2025-01", "expires": "2028-01",
        "certificate_quote": "AWS Certified Solutions Architect - Associate | issued 2025-01 | expires 2028-01",
        "experience_score": 100, "certificate_score": 100,
        "experience_reason": "Hai công việc Data Engineer 3 năm và 4 năm chồng 1 năm: hợp khoảng là 6 năm, không phải 7.",
        "certificate_reason": "Đúng chứng chỉ AWS Solutions Architect cấp Associate, còn hiệu lực tới 2028-01.",
    },
    {
        "id": "en-boundary-devops-expired", "jd_id": "en-boundary-devops", "name": "PHAM GIA LINH",
        "summary": "DevOps Engineer operating release infrastructure and service monitoring.",
        "skill_line": "Technical skills: Kubernetes, Docker, Terraform, AWS, Jenkins, Prometheus, Ansible, Grafana.",
        "skills": ["Kubernetes", "Docker", "Terraform", "AWS", "Jenkins", "Prometheus", "Ansible", "Grafana"],
        "jobs": [("DevOps Engineer", "Atlas Release Systems", "2020-02", "2025-02", [
            "DevOps Engineer maintaining Kubernetes deployments and Docker images on AWS.",
            "Managed Terraform infrastructure and Jenkins pipelines; monitored services with Prometheus and Grafana.",
            "Automated host configuration using Ansible."])],
        "certificate": "CKS", "issued": "2022-01", "expires": "2024-01",
        "certificate_quote": "CKS (expired) | issued 2022-01 | expires 2024-01",
        "experience_score": 100, "certificate_score": 0,
        "experience_reason": "Timeline 2020-02–2025-02 chứng minh 5 năm DevOps, vượt yêu cầu 4 năm.",
        "certificate_reason": "Đúng tên CKS nhưng đã hết hạn 2024-01; không cho điểm chỉ vì tên khớp.",
    },
    {
        "id": "en-boundary-devops-mismatch", "jd_id": "en-boundary-devops", "name": "DO ANH TU",
        "summary": "DevOps Engineer maintaining container images and infrastructure definitions.",
        "skill_line": "Technical skills: Docker, Terraform, AWS, GitLab CI.",
        "skills": ["Docker", "Terraform", "AWS", "GitLab CI"],
        "jobs": [("DevOps Engineer", "Nimbus Retail", None, None, [
            "Maintained Docker images and Terraform definitions on AWS.",
            "Operated release pipelines with GitLab CI."])],
        "certificate": "CKAD", "issued": "2025-01", "expires": "2028-01",
        "certificate_quote": "CKAD | issued 2025-01 | expires 2028-01",
        "experience_score": None, "certificate_score": 0,
        "experience_reason": "Có vai trò DevOps nhưng không có ngày công việc hoặc số năm; giữ unknown [0,100], không tự suy 4 năm.",
        "certificate_reason": "CKAD còn hiệu lực không thay thế CKS; AWS/GitLab CI không chứng minh những công cụ khác.",
    },
]


def _jd_source(spec: dict[str, Any]) -> str:
    """Render authored new JD sources, including explicit overlap and certificate restrictions."""
    labels = ("Kỹ năng bắt buộc", "Kỹ năng ưu tiên", "Kinh nghiệm", "Học vấn", "Chứng chỉ")
    if spec["role"] == "DevOps Engineer":
        labels = ("Required skills", "Preferred skills", "Experience requirements", "Education requirements", "Required certifications")
    return "\n".join(["JOB DESCRIPTION", spec["title"], spec["description"], labels[0] + ":",
        *["- " + _group_name(item) for item in spec["required"]], labels[1] + ":",
        *["- " + item for item in spec["preferred"]], labels[2] + ":", spec["experience"],
        labels[3] + ":", "Bachelor of Computer Science.", labels[4] + ":", spec["certificate_quote"]])


def _work_sources(spec: dict[str, Any]) -> list[str]:
    """Keep work ranges explicit where supplied, without inventing missing dates or tenure."""
    lines = []
    for role, company, start, end, responsibilities in spec["jobs"]:
        lines.append(role + " | " + company)
        if start and end:
            lines.append(start + " - " + end)
        lines.extend("- " + line for line in responsibilities)
    return lines


def _cv_source(spec: dict[str, Any]) -> str:
    """Create fictional CV text with new work histories and independently chosen edge cases."""
    return "\n".join(["CURRICULUM VITAE", spec["name"], "Professional summary:", spec["summary"],
        spec["skill_line"], "Work experience:", *_work_sources(spec), "Education:", EDUCATION,
        "Certifications:", spec["certificate_quote"]])


def _jd_reference(spec: dict[str, Any]) -> JDReference:
    """Declare the intended parse without executing the production JD parser."""
    groups = [SkillGroup(name=_group_name(item), alternatives=[item] if isinstance(item, str) else item,
                        required=required) for required, items in ((True, spec["required"]), (False, spec["preferred"]))
              for item in items]
    jd = StructuredJD(job_title=spec["title"],
        required_skills=[{"name": group.name, "alternatives": group.alternatives if len(group.alternatives) > 1 else [],
                         "evidence": _evidence(group.name, "skills")} for group in groups if group.required],
        preferred_skills=[{"name": group.name, "evidence": _evidence(group.name, "skills")}
                          for group in groups if not group.required],
        experience_requirements=[{"minimum_years_relevant": spec["years"], "relevant_roles": [spec["role"]],
                                  "evidence": _evidence(spec["experience"], "experience")}],
        education_requirements=[{"minimum_level": "Bachelor", "fields_of_study": ["Computer Science"],
                                 "evidence": _evidence("Bachelor of Computer Science.", "education")}],
        certification_requirements=[{"name": spec["certificate"], "evidence": _evidence(spec["certificate_quote"], "certifications")}])
    return JDReference(jd_sha256=hashlib.sha256(_jd_source(spec).encode()).hexdigest(), structured_jd=jd,
        skill_groups=groups, decisions_to_review=["Trọng số năm nhóm 40/25/10/10/15; OR là một unit, các dòng riêng là AND.",
            "Không cộng đôi thời gian trùng nhau; không suy số năm từ vai trò nếu CV thiếu timeline.",
            "Chứng chỉ phải đúng định danh và còn hiệu lực; CKA/CKAD không thay CKS; GitLab CI không tự thay Jenkins/GitHub Actions."])


def _cv_reference(spec: dict[str, Any]) -> StructuredCV:
    """Author source-grounded CV fields; absent dates and undeclared total years remain null."""
    return StructuredCV(personal_info={"full_name": spec["name"]}, professional_summary=spec["summary"],
        skills=[{"name": name, "evidence_status": "supported", "evidence": _evidence(spec["skill_line"], "skills")}
                for name in spec["skills"]],
        work_experience=[{"position": role, "company": company, "start_date": start, "end_date": end,
            "responsibilities": responsibilities, "evidence": _evidence(role + " | " + company, "work_experience")
            + (_evidence(start + " - " + end, "work_experience") if start and end else [])
            + [quote for line in responsibilities for quote in _evidence(line, "work_experience")]}
            for role, company, start, end, responsibilities in spec["jobs"]],
        education=[{"degree": "Bachelor", "field_of_study": "Computer Science", "evidence": _evidence(EDUCATION, "education")}],
        certifications=[{"name": spec["certificate"], "issued_date": spec["issued"], "expiration_date": spec["expires"],
                         "evidence": _evidence(spec["certificate_quote"], "certifications")}])


def _criteria(spec: dict[str, Any], jd: JDReference, cv: StructuredCV) -> list[CriterionExpectation]:
    """Freeze manually reasoned group scores, with unknown duration represented as an interval."""
    source = JD_SPECS[spec["jd_id"]]
    labels = _skill_answers(cv, jd)
    result = [_criterion((key, skill_group_score([group for group in jd.skill_groups if group.required == required], labels, 1)),
        "Tỷ lệ unit kỹ năng có bằng chứng; OR chỉ cần một lựa chọn, không thay công cụ.",
        ([spec["skill_line"]], [group.name for group in jd.skill_groups if group.required == required]))
        for key, required in (("required_skills", True), ("preferred_projects", False))]
    work_quotes = [quote.text for item in cv.work_experience for quote in item.evidence]
    result.append(_criterion(("relevant_experience", spec["experience_score"]), spec["experience_reason"],
        (work_quotes, [source["experience"]])))
    result.append(_criterion(("education", 100), "Bachelor và Computer Science thuộc cùng một bằng cấp.",
        ([EDUCATION], ["Bachelor of Computer Science."])))
    result.append(_criterion(("certifications", spec["certificate_score"]), spec["certificate_reason"],
        ([spec["certificate_quote"]], [source["certificate_quote"]])))
    return result


def _case(spec: dict[str, Any], jd: JDReference) -> dict[str, Any]:
    """Keep expected answers separate from the new source texts passed to each benchmark method."""
    cv = _cv_reference(spec)
    labels = _skill_answers(cv, jd)
    criteria = _criteria(spec, jd, cv)
    reference = CaseReference(jd_id=spec["jd_id"], cv_sha256=hashlib.sha256(_cv_source(spec).encode()).hexdigest(),
        structured_cv=cv, skill_expectations=labels, criterion_expectations=criteria,
        expected_score=expected_score(criteria, WEIGHTS), notes=[
            "Đáp án độc lập đề xuất trước chạy; chưa được người dùng duyệt, không lấy kết quả app làm đáp án.",
            "Kiểm tra parse timeline riêng: ca Data có hợp khoảng 6 năm; ca DevOps thiếu ngày không được bịa ngày/số năm.",
            "State unknown được đánh giá riêng; khoảng điểm không bị thay bằng midpoint và không tính như điểm cố định trong MAE."])
    matches = {label.requirement: label.method != "none" for label in labels}
    return {"id": spec["id"], "jd_text": _jd_source(JD_SPECS[spec["jd_id"]]), "cv_text": _cv_source(spec),
        "expected_relevant": technical_label(reference.expected_score, 70),
        "expected_skill_matches": {group.name: any(matches[name] for name in group.alternatives) for group in jd.skill_groups},
        "expected_criterion_states": criterion_states(criteria),
        "reference": reference.model_dump(mode="json")}


def build_dataset() -> Dataset:
    """Validate pending references with existing offline contracts, never with production predictions."""
    references = {key: _jd_reference(spec) for key, spec in JD_SPECS.items()}
    metadata = ReferenceMetadata(rubric_version="mvp40-five-group-v3", created_on="2026-10-16",
        author="AI-assisted proposal; human review pending", source_dataset="benchmark/build_smoke_boundary.py",
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(), production_scoring_version="hybrid-fit-v19-grounded-related-tenure",
        policy=["Năm nhóm 40/25/10/10/15; threshold 70; tolerance ±2 cho điểm cố định.",
                "State độc lập khỏi score: 0 điểm ghi nhận có thể unknown nếu thiếu bằng chứng; err nếu đã đối chiếu không đáp ứng.",
                "Timeline trùng tính hợp khoảng; chứng chỉ hết hạn không được chấm như còn hiệu lực.",
                "Thiếu ngày/số năm giữ unknown interval; không coi GitLab CI tương đương Jenkins/GitHub Actions."],
        limitations=["Ba CV hư cấu, hai JD mới; chỉ text → parse → matching → nhận xét, không có upload/DB/UI/injection.",
                     "Một lần lặp không đo độ ổn định; người dùng cần duyệt trước khi gọi là golden.",
                     "Tái sử dụng helper khai báo nguồn/nhãn literal từ build_smoke_followup; không gọi parser/scorer sản phẩm."])
    return Dataset(name="matching-boundary-smoke-20261016-five-group-v19", weights=WEIGHTS,
        reference_metadata=metadata, reference_jds=references,
        cases=[_case(spec, references[spec["jd_id"]]) for spec in CV_SPECS])


def main() -> None:
    """Validate only by default; create a separate dataset only with --write-new and no overwrite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-new", action="store_true")
    args = parser.parse_args()
    dataset = build_dataset()
    if args.write_new:
        if OUTPUT.exists():
            raise SystemExit("Dataset already exists; no review material was overwritten")
        OUTPUT.write_text(dataset.model_dump_json(indent=2) + "\n", encoding="utf-8")
    for case in dataset.cases:
        target = case.reference.expected_score
        print(f"{case.id}: expected={target.fit_score}, interval=[{target.minimum}, {target.maximum}], relevant={case.expected_relevant}")
    print("Three new pairs / two JDs; provisional; no AI calls.")


if __name__ == "__main__":
    main()
