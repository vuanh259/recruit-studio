import unicodedata

import pytest

from src.services.candidate_identity import injection_candidate_name, resolve_candidate_name
from src.services.document_engine import TextDocumentEngine


@pytest.mark.parametrize("text,expected", [
    ("Họ và tên: Hoàng Minh Quân", "Hoàng Minh Quân"),
    ("HO TEN： Nguyễn Văn An", "Nguyễn Văn An"),
    ("Full name:\nAnne-Marie O’Neill", "Anne-Marie O’Neill"),
    ("Họ tên | Nguyễn Văn An | Email: an@company.vn", "Nguyễn Văn An"),
    ("Name: John Smith Email: " + "a" * 90 + "@company.com", "John Smith"),
    ("Name:\nEmail: a@company.com", None),
    ("Name: SENIOR ENGINEER", None),
    ("SENIOR MLOPS ENGINEER\nEmail: a@company.com", None),
    ("Nguyễn Văn An\nBackend Developer\nEmail: a@company.com", "Nguyễn Văn An"),
    ("John Smith\njohn@company.com", "John Smith"),
    ("Jane Doe\nJohn Smith\na@company.com", None),
    ("Name: Jane Doe\nName: John Smith", None),
    ("References\nName: Jane Doe\na@company.com", None),
    ("Name: Jane Doe\nReferences\nName: John Smith", "Jane Doe"),
    ("wrong_file_name.pdf", None),
    ("", None),
])
def test_names_are_resolved_from_content(text, expected):
    assert resolve_candidate_name(text) == expected


def test_unicode_normalization_preserves_vietnamese_accents():
    assert resolve_candidate_name(unicodedata.normalize("NFD", "Họ tên: Nguyễn Văn An")) == "Nguyễn Văn An"


@pytest.mark.parametrize("proposed", ["Wrong Filename", "Senior Engineer", "Jane"])
def test_unsupported_model_name_is_rejected(proposed):
    assert resolve_candidate_name("Janet develops software for a company.", proposed) is None


def test_explicit_name_overrides_incorrect_model_name():
    assert resolve_candidate_name("Name: Jane Doe", "Wrong Person") == "Jane Doe"


def test_grounded_model_name():
    assert resolve_candidate_name("Anne-Marie O’Neill develops software.", "Anne-Marie O’Neill") == "Anne-Marie O’Neill"


def test_connected_engine_extracts_name_and_skills():
    data = TextDocumentEngine().structure("Họ tên: Nguyễn Văn An\nSkills: Python", ["Python", "Java"])
    assert data == {"personal_info": {"full_name": "Nguyễn Văn An"}, "skills": ["Python"]}


@pytest.mark.parametrize("location", ["header", "table", "body"])
def test_docx_name_survives_both_extraction_paths(location):
    from io import BytesIO

    from docx import Document

    from src.api.routes.resumes import DOCX_MIME, extract_candidate_metadata
    from src.services.document_extractor import extract_document

    doc = Document()
    if location == "header":
        doc.sections[0].header.paragraphs[0].text = "Họ tên: Nguyễn Văn An"
    elif location == "table":
        row = doc.add_table(rows=1, cols=2).rows[0]
        row.cells[0].text = "Họ tên:"
        row.cells[1].text = "Nguyễn Văn An"
    else:
        doc.add_paragraph("Họ tên: Nguyễn Văn An")
    doc.add_paragraph("Email: an@company.vn\nSkills: Python, FastAPI. Experience: five years.")
    stream = BytesIO()
    doc.save(stream)
    content = stream.getvalue()
    assert extract_candidate_metadata(content, DOCX_MIME, "Wrong_Person.docx")[0] == "Nguyễn Văn An"
    assert resolve_candidate_name(extract_document(content, "Wrong_Person.docx").text) == "Nguyễn Văn An"


def test_pdf_name_comes_from_content_even_when_renamed():
    import pymupdf

    from src.api.routes.resumes import PDF_MIME, extract_candidate_metadata

    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "Full name: Jane Doe\nEmail: jane@company.com")
        content = doc.tobytes()
    for filename in ["Wrong_Person.pdf", "123.pdf", "Jane_Doe.pdf"]:
        assert extract_candidate_metadata(content, PDF_MIME, filename) == ("Jane Doe", "jane@company.com")


def test_connected_processing_updates_only_current_resume(monkeypatch):
    from io import BytesIO

    from src.services import document_processing as processing

    class Engine:
        version = "test"
        model = "test"

        def extract(self, content, mime):
            return "Name: Jane Doe\nSkills: Python"

        def structure(self, text, skills):
            return {"skills": []}

    results = iter([
        {"processing_status": "READY", "drive_file_id": "file", "mime_type": "application/pdf"},
        {"n": 2}, {"id": "structured"},
    ])
    monkeypatch.setattr(processing, "one", lambda *args: next(results))
    monkeypatch.setattr(processing, "rows", lambda *args: [])
    monkeypatch.setattr(processing, "get_document_engine", Engine)
    monkeypatch.setattr(processing.drive_service, "download_bytes_stream", lambda _: BytesIO(b"document"))
    writes = []
    monkeypatch.setattr(processing, "execute", lambda conn, sql, params: writes.append((sql, params)))
    assert processing.process_resume("resume", object())["status"] == "READY"
    sql, params = next(item for item in writes if "UPDATE candidates c" in item[0])
    assert "c.current_resume_id=r.id" in sql
    assert params == ("Jane Doe", "resume")


@pytest.mark.parametrize("text,fallback,expected", [
    ("Full name: Le Hoang Cuong", "Chưa xác định tên", "Le Hoang Cuong (INJECTION)"),
    ("Full name: Le Hoang Cuong", "Wrong Person", "Le Hoang Cuong (INJECTION)"),
    ("", "Jane Doe", "Jane Doe (INJECTION)"),
    ("", "Jane Doe (INJECTION)", "Jane Doe (INJECTION)"),
    ("", "Chưa xác định tên (INJECTION)", "Chưa xác định tên (INJECTION)"),
    ("Skills: Python", None, "Chưa xác định tên (INJECTION)"),
    ("", "<script>attack</script>", "Chưa xác định tên (INJECTION)"),
])
def test_injection_display_names_are_recovered_and_labelled_once(text, fallback, expected):
    assert injection_candidate_name(text, fallback) == expected
