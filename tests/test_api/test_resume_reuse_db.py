"""Exact-byte reuse and current-version behavior on disposable PostgreSQL."""

import hashlib
import io
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException, UploadFile
from starlette.datastructures import Headers

from src.api.routes import resumes

CONTENT = b"%PDF-1.7\nCV test content"


def pdf(name="cv.pdf", content=CONTENT):
    return UploadFile(
        file=io.BytesIO(content), filename=name,
        headers=Headers({"content-type": "application/pdf"}),
    )


def test_saved_cv_reused_across_jobs_and_old_version_keeps_newest(pg_db, monkeypatch):
    digest = hashlib.sha256(CONTENT).hexdigest()
    with pg_db.cursor() as cur:
        cur.execute("INSERT INTO candidates(full_name,email) VALUES ('Saved Person','saved@company.vn') RETURNING id")
        candidate_id = cur.fetchone()[0]
        cur.execute("INSERT INTO jobs(title,status) VALUES ('AI Engineer','OPEN') RETURNING id")
        first_job = cur.fetchone()[0]
        cur.execute("INSERT INTO jobs(title,status) VALUES ('ML Engineer','OPEN') RETURNING id")
        second_job = cur.fetchone()[0]
        cur.execute("INSERT INTO jobs(title,status) VALUES ('Data Engineer','OPEN') RETURNING id")
        third_job = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO candidate_resumes(candidate_id,drive_file_id,file_name,mime_type,size_bytes,content_sha256,cv_version) "
            "VALUES (%s,'stored-v1','old.pdf','application/pdf',%s,%s,1) RETURNING id",
            (candidate_id, len(CONTENT), digest),
        )
        old_resume = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO candidate_resumes(candidate_id,drive_file_id,file_name,mime_type,size_bytes,content_sha256,cv_version) "
            "VALUES (%s,'stored-v2','new.pdf','application/pdf',20,%s,2) RETURNING id",
            (candidate_id, "f" * 64),
        )
        newest_resume = cur.fetchone()[0]
        cur.execute("UPDATE candidates SET current_resume_id=%s WHERE id=%s", (newest_resume, candidate_id))
        cur.execute(
            "INSERT INTO job_applications(candidate_id,resume_id,job_id) VALUES (%s,%s,%s) RETURNING id",
            (candidate_id, old_resume, first_job),
        )
        first_application = cur.fetchone()[0]
    pg_db.commit()

    drive = MagicMock()
    drive.generate_file_id.side_effect = ["journal-retry", "journal-other-job", "journal-conflict", "journal-new-version"]
    monkeypatch.setattr(resumes, "drive_service", drive)
    monkeypatch.setattr(resumes, "cleanup_upload", MagicMock())

    checked = resumes.check_stored_cvs(
        resumes.ResumeHashCheck(job_id=first_job, hashes=[digest]), pg_db,
    )["items"][0]
    assert checked["application_id"] == str(first_application)
    assert checked["resume_id"] == str(old_resume)

    retry = resumes.upload_cv("", "", first_job, pdf("renamed.pdf"), pg_db)
    assert retry["already_applied"] is True
    assert retry["resume_id"] == str(old_resume)

    reused = resumes.upload_cv("", "", second_job, pdf("another-name.pdf"), pg_db)
    assert reused["reused"] is True
    assert reused["already_applied"] is False
    assert reused["resume_id"] == str(old_resume)
    drive.upload_document.assert_not_called()

    with pg_db.cursor() as cur:
        cur.execute("SELECT current_resume_id FROM candidates WHERE id=%s", (candidate_id,))
        assert cur.fetchone()[0] == newest_resume
        cur.execute("SELECT count(*) FROM candidate_resumes WHERE content_sha256=%s", (digest,))
        assert cur.fetchone()[0] == 1

    new_content = b"%PDF-1.7\nUpdated CV test content"
    # One active application per candidate/job: new bytes must not silently replace history.
    with pytest.raises(HTTPException) as error:
        resumes.upload_cv("Saved Person", "saved@company.vn", second_job, pdf("updated.pdf", new_content), pg_db)
    assert error.value.status_code == 409
    with pg_db.cursor() as cur:
        cur.execute("SELECT current_resume_id FROM candidates WHERE id=%s", (candidate_id,))
        assert cur.fetchone()[0] == newest_resume
    drive.upload_document.reset_mock()
    updated = resumes.upload_cv("Saved Person", "saved@company.vn", third_job, pdf("updated.pdf", new_content), pg_db)
    assert updated["reused"] is False
    assert updated["cv_version"] == 3
    drive.upload_document.assert_called_once()
    with pg_db.cursor() as cur:
        cur.execute("SELECT current_resume_id FROM candidates WHERE id=%s", (candidate_id,))
        assert str(cur.fetchone()[0]) == updated["resume_id"]
