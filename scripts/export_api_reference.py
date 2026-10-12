"""Export local OpenAPI, Vietnamese reference and a runnable Postman collection.

Run: python -m scripts.export_api_reference (no database connection required).
"""
import json
import re
from pathlib import Path

from src.main import app

OUT = Path(__file__).resolve().parents[1] / "docs" / "api"
SPEC = app.openapi()
SCHEMAS = SPEC["components"]["schemas"]
JOB = {"title": "Backend Developer", "department": "Engineering", "hiring_manager": "Hiring Manager Demo", "body": "Backend Developer. Required skills: Python, SQL.", "status": "OPEN"}
SECRET_VARIABLES = {"login_password", "session_token"}
EXAMPLES = {
    "JobCreate": JOB,
    "JobStatusUpdate": {"status": "OPEN"},
    "WeightsConfig": {"required_skills": .40, "relevant_experience": .25, "education": .10, "preferred_projects": .10, "certifications": .15},
    "JDAnalysisRequest": {"body": JOB["body"]},
    "ConfirmedCriteria": {"required_skills": ["Python", "SQL"], "preferred_skills": [], "experience_requirements": [], "education_requirements": []},
    "RecruiterDecisionRequest": {"status": "REJECT", "reason": "Chưa phù hợp đợt tuyển hiện tại", "reason_category": "OTHER"},
    "CriterionReviewRequest": {"review": "accepted", "note": "HR đã kiểm tra bằng chứng"},
    "InterviewScoreSubmit": {"score": 4, "notes": "Trả lời đúng và có ví dụ"},
    "AttachResumeRequest": {"resume_id": "{{resume_id}}"},
    "DriveResumeImport": {"url": "{{drive_url}}", "candidate_name": "{{candidate_name}}", "candidate_email": "{{candidate_email}}", "job_id": "{{job_id}}"},
    "ChatRequest": {"message": "Hướng dẫn sàng lọc hồ sơ"},
}


def resolve(schema):
    return SCHEMAS[schema["$ref"].split("/")[-1]] if "$ref" in schema else schema


def sample(schema):
    if "$ref" in schema:
        name = schema["$ref"].split("/")[-1]
        if name in EXAMPLES:
            return EXAMPLES[name]
    schema = resolve(schema)
    if "default" in schema:
        return schema["default"]
    if "anyOf" in schema:
        return sample(next(s for s in schema["anyOf"] if s.get("type") != "null"))
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {k: sample(v) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        return []
    if kind in ("integer", "number"):
        return schema.get("minimum", 0)
    if kind == "boolean":
        return False
    return "example"


def make_request(method, path, op):
    url = "{{base_url}}" + re.sub(r"\{([^}]+)\}", r"{{\1}}", path)
    query = []
    for p in op.get("parameters", []):
        if p["in"] == "query":
            query.append({"key": p["name"], "value": str(p["schema"].get("default", "")), "disabled": "default" not in p["schema"]})
    active = [p for p in query if not p["disabled"]]
    if active:
        url += "?" + "&".join(p["key"] + "=" + p["value"] for p in active)
    req = {"method": method.upper(), "header": [], "url": {"raw": url, "host": ["{{base_url}}"], "path": re.sub(r"\{([^}]+)\}", r"{{\1}}", path).strip("/").split("/"), "query": query}, "description": op.get("summary", "")}
    if path == "/health":
        req["auth"] = {"type": "noauth"}
    if method == "post" and path.endswith("/screening"):
        req["header"].append({"key": "Idempotency-Key", "value": "{{run_key}}"})
    content = op.get("requestBody", {}).get("content", {})
    if "application/json" in content:
        req["header"].append({"key": "Content-Type", "value": "application/json"})
        req["body"] = {"mode": "raw", "raw": json.dumps(sample(content["application/json"]["schema"]), ensure_ascii=False, indent=2), "options": {"raw": {"language": "json"}}}
    elif "multipart/form-data" in content:
        fields = resolve(content["multipart/form-data"]["schema"])["properties"]
        req["body"] = {"mode": "formdata", "formdata": [{"key": k, "type": "file", "src": ""} if k == "file" else {"key": k, "type": "text", "value": JOB["title"] if k == "title" else "{{" + k + "}}"} for k in fields]}
        req["description"] += "\nChọn file PDF/DOCX ở Body > form-data > file. Không tự đặt Content-Type multipart."
    codes = [int(c) for c in op["responses"] if c.isdigit() and int(c) < 300]
    script = [f"const ok = {json.dumps(codes)}.includes(pm.response.code);", "pm.test('HTTP thành công', () => pm.expect(ok).to.eql(true));", "if (!ok) { pm.execution.setNextRequest(null); }", "if (ok && pm.response.headers.get('Content-Type')?.includes('json')) {", "  const d = pm.response.json();"]
    if path.endswith("/process"):
        script += ["  pm.test('CV phải READY', () => pm.expect(d.status).to.eql('READY'));", "  if (d.status !== 'READY') pm.execution.setNextRequest(null);"]
    mappings = {}
    if path in ("/api/v1/jobs", "/api/v1/jobs/upload", "/api/v1/jobs/{job_id}") and method != "get":
        mappings = {"job_id": "d.id", "jd_id": "d.jd_id"}
    if path in ("/api/v1/resumes/upload", "/api/v1/resumes/import-drive"):
        mappings = {k: "d." + k for k in ("candidate_id", "resume_id", "application_id", "drive_file_id")}
        script.append("  pm.collectionVariables.set('run_key', pm.variables.replaceIn('{{$guid}}'));")
    if path.endswith("/applications"):
        mappings = {"application_id": "d.application_id"}
        script.append("  pm.collectionVariables.set('run_key', pm.variables.replaceIn('{{$guid}}'));")
    if path.endswith("/criteria"):
        mappings = {"jd_id": "d.jd_id", "structured_jd_id": "d.structured_jd_id"}
    if path.endswith("/screening"):
        mappings = {"screening_result_id": "d.screening_result_id"}
        if method == "get":
            mappings["criterion_key"] = "d.criteria?.[0]?.key"
    if path.endswith("/interviews/generate") or path.endswith("/interviews"):
        mappings = {"evaluation_id": "d[0]?.id"}
    for key, expr in mappings.items():
        script.append(f"  if ({expr}) pm.collectionVariables.set('{key}', {expr});")
    script.append("}")
    return {"name": method.upper() + " " + path, "request": req, "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": script}}]}


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    operations = {(m, p): op for p, item in SPEC["paths"].items() for m, op in item.items() if m in {"get", "post", "put", "patch", "delete"}}
    reference = [make_request(m, p, op) for (m, p), op in operations.items()]
    flow = [("get", "/health"), ("post", "/api/v1/jobs"), ("post", "/api/v1/jobs/{job_id}/analyze"), ("post", "/api/v1/jobs/{job_id}/criteria"), ("post", "/api/v1/resumes/upload"), ("post", "/api/v1/resumes/{resume_id}/process"), ("post", "/api/v1/applications/{application_id}/screening"), ("get", "/api/v1/applications/{application_id}/screening"), ("get", "/api/v1/jobs/{job_id}/candidates"), ("post", "/api/v1/applications/{application_id}/criteria/{criterion_key}/review"), ("post", "/api/v1/applications/{application_id}/interviews/generate"), ("put", "/api/v1/interviews/{evaluation_id}/score"), ("get", "/api/v1/applications/{application_id}/scorecard"), ("post", "/api/v1/applications/{application_id}/decision"), ("get", "/api/v1/resumes/library")]
    login = make_request("post", "/api/v1/auth/login", operations["post", "/api/v1/auth/login"])
    login["request"]["auth"] = {"type": "noauth"}
    login["request"]["body"]["raw"] = json.dumps({"email": "{{login_email}}", "password": "{{login_password}}"}, ensure_ascii=False, indent=2)
    login["event"][0]["script"]["exec"].append("if (pm.response.code === 200) pm.environment.set('session_token', pm.response.json().token);")
    workflow = [login] + [make_request(m, p, operations[m, p]) for m, p in flow]
    for i, item in enumerate(workflow, 1):
        item["name"] = f"{i:02}. " + item["name"]
    rediscovery = []
    for m, p in [("post", "/api/v1/jobs"), ("post", "/api/v1/jobs/{job_id}/criteria"), ("get", "/api/v1/jds/{jd_id}/recommendations"), ("post", "/api/v1/jobs/{job_id}/applications")]:
        item = make_request(m, p, operations[m, p])
        encoded = json.dumps(item, ensure_ascii=False).replace("{{job_id}}", "{{target_job_id}}").replace("{{jd_id}}", "{{target_jd_id}}").replace("'job_id'", "'target_job_id'").replace("'jd_id'", "'target_jd_id'")
        item = json.loads(encoded)
        if p.endswith("recommendations"):
            item["event"][0]["script"]["exec"] += ["const result = pm.response.json();", "pm.test('Điểm đề xuất > 85', () => (result.items || []).forEach(x => pm.expect(x.score).to.be.above(85)));", "if (result.items?.length) pm.collectionVariables.set('suggested_resume_id', result.items[0].resume_id);", "else { pm.collectionVariables.unset('suggested_resume_id'); pm.execution.setNextRequest(null); }"]
        if p.endswith("/applications"):
            item["request"]["body"]["raw"] = json.dumps({"resume_id": "{{suggested_resume_id}}"})
        rediscovery.append(item)
    variables = ["job_id", "jd_id", "target_job_id", "target_jd_id", "candidate_id", "resume_id", "suggested_resume_id", "application_id", "drive_file_id", "structured_jd_id", "screening_result_id", "criterion_key", "evaluation_id", "run_key"]
    collection = {"info": {"name": "Recruit Studio — Backend hiện tại", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json", "description": "Đọc README.md. Chạy 00 để đăng nhập (lưu session_token vào environment), sau đó chạy riêng folder 01 và 02. Folder 03 là tham chiếu, không Run toàn collection. Upload cần chọn PDF/DOCX ở máy. Thao tác tạo dữ liệu thật trong DB đang cấu hình."}, "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{session_token}}", "type": "string"}]}, "variable": [{"key": k, "value": "", "type": "string"} for k in variables], "event": [{"listen": "prerequest", "script": {"type": "text/javascript", "exec": ["if (!pm.collectionVariables.get('run_key')) pm.collectionVariables.set('run_key', pm.variables.replaceIn('{{$guid}}'));"]}}], "item": [{"name": "01 - Luồng tuyển dụng (chạy theo thứ tự)", "item": workflow}, {"name": "02 - Đề xuất lại sau khi REJECT", "item": rediscovery}, {"name": "03 - Toàn bộ API (gửi riêng từng request)", "item": reference}]}
    environment = {"name": "Recruit Studio Local", "_postman_variable_scope": "environment", "values": [{"key": k, "value": v, "enabled": True, "type": "secret" if k in SECRET_VARIABLES else "default"} for k, v in {"base_url": "http://127.0.0.1:8000", "login_email": "", "login_password": "", "session_token": "", "candidate_name": "Ứng viên Demo", "candidate_email": "demo.candidate@example.com", "drive_url": ""}.items()]}
    for name, data in [("openapi.json", SPEC), ("Recruit_Studio.postman_collection.json", collection), ("Recruit_Studio.local.postman_environment.json", environment)]:
        (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# API reference — Recruit Studio", "", f"Có **{len(operations)} API**. Sinh từ `src.main:app`. Đường dẫn bên dưới tính từ `http://127.0.0.1:8000`.", "", "Hướng dẫn chạy và Postman: [README](README.md). Quy tắc nghiệp vụ: [quickstart](../backend-frontend-quickstart.md).", "", "Các API nghiệp vụ dưới `/api/v1/*` cần `Authorization: Bearer <session_token>`, lấy từ `POST /api/v1/auth/login`; `/health`, `/api/v1/auth/login` và `/api/v1/auth/register` không cần token.", "", "## Danh sách API", "", "| Method | Path | Chức năng |", "|---|---|---|"]
    for (m, p), op in operations.items():
        lines.append(f"| {m.upper()} | `{p}` | {op.get('summary', '')} |")
    for (m, p), op in operations.items():
        lines += ["", f"## {m.upper()} {p}", "", op.get("summary", ""), ""]
        for par in op.get("parameters", []):
            lines.append(f"- `{par['name']}` ({par['in']}): {'bắt buộc' if par.get('required') else 'tùy chọn'}; schema `{json.dumps(par['schema'], ensure_ascii=False)}`.")
        content = op.get("requestBody", {}).get("content", {})
        for mime, definition in content.items():
            lines += ["", f"Body: `{mime}`", "", "```json", json.dumps(sample(definition["schema"]), ensure_ascii=False, indent=2), "```"]
            if mime == "multipart/form-data":
                lines += ["", "Trong Postman chọn **Body → form-data**; `file` phải đổi sang kiểu **File** và chọn PDF/DOCX thật. Các trường còn lại là Text."]
        if not content:
            lines.append("Không có request body.")
        lines += ["", "Response thành công:"]
        for code, response in op["responses"].items():
            if code.startswith("2"):
                schema = response.get("content", {}).get("application/json", {}).get("schema", {})
                lines.append(f"- HTTP {code}; schema: `{json.dumps(schema, ensure_ascii=False)}`.")
                if not schema:
                    lines.append("  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.")
    lines += ["", "## Cấu trúc dữ liệu", "", "`required` chỉ trường bắt buộc; `default`, `enum`, `minimum`, `maximum` là giới hạn do backend khai báo. Các UUID trong URL phải lấy từ response, không dùng tên ứng viên."]
    for name, schema in SCHEMAS.items():
        lines += ["", f"### {name}", "", "```json", json.dumps(schema, ensure_ascii=False, indent=2), "```"]
    (OUT / "API_REFERENCE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert len(reference) == len(operations)
    assert not environment["values"][1]["value"]
    print(f"Exported {len(operations)} API operations into {OUT}")


if __name__ == "__main__":
    main()
