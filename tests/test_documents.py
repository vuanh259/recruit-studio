import io

import pymupdf
import pytest
from docx import Document
from fastapi import HTTPException

from src.services.document_processing import extract_text
from src.services.drive_import import extract_drive_id


def test_real_pdf_text_extraction():
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "Python SQL experience on real projects")
        content = doc.tobytes()
    assert "Python SQL" in extract_text(content, "application/pdf")


def test_scan_only_pdf_is_rejected_without_ocr():
    with pymupdf.open() as doc:
        doc.new_page()
        content = doc.tobytes()
    with pytest.raises(HTTPException) as error:
        extract_text(content, "application/pdf")
    assert "No usable text" in error.value.detail


def test_docx_table_text_extracted():
    doc = Document()
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Python SQL inside a curriculum vitae table"
    stream = io.BytesIO()
    doc.save(stream)
    assert "Python SQL" in extract_text(
        stream.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://evil.example/file/d/abc123",
        "http://drive.google.com/file/d/abc123",
        "https://drive.google.com.evil.example/file/d/abc123",
    ],
)
def test_drive_import_rejects_non_drive_hosts(url):
    with pytest.raises(HTTPException):
        extract_drive_id(url)


def test_drive_import_extracts_id_only():
    assert extract_drive_id("https://drive.google.com/file/d/abc123/view") == "abc123"
    assert extract_drive_id("https://drive.google.com/open?id=abc123") == "abc123"


def test_jd_file_upload_persists_original_drive_reference(api, pg_db):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "Python SQL required for this engineering position")
        content = doc.tobytes()
    response = api.post(
        "/api/v1/jobs/upload", data={"title": "Uploaded role"}, files={"file": ("jd.pdf", content, "application/pdf")}
    )
    assert response.status_code == 201, response.text
    job = response.json()
    with pg_db.cursor() as cur:
        cur.execute(
            "SELECT j.drive_file_id,u.state FROM jds j JOIN drive_uploads u ON u.drive_file_id=j.drive_file_id WHERE j.id=%s",
            (job["jd_id"],),
        )
        file_id, state = cur.fetchone()
        assert file_id and state == "ATTACHED"
