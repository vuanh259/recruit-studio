from src.models.document import DocumentType, ExtractedDocument
from src.services import document_cache


def _fake_extract(calls):
    def extract(content, filename):
        calls.append(filename)
        return ExtractedDocument(
            filename=filename, document_type=DocumentType.PDF, text="x" * 60, character_count=60,
        )
    return extract


def test_cached_extract_reads_identical_bytes_once(monkeypatch):
    document_cache.clear()
    calls = []
    monkeypatch.setattr(document_cache, "extract_document", _fake_extract(calls))

    first = document_cache.cached_extract(b"same-bytes", "a.pdf")
    second = document_cache.cached_extract(b"same-bytes", "renamed.pdf")

    assert calls == ["a.pdf"]
    assert second.text == first.text
    assert second.filename == "renamed.pdf"


def test_cached_extract_does_not_cache_errors(monkeypatch):
    document_cache.clear()
    calls = []

    def failing(content, filename):
        calls.append(filename)
        raise ValueError("bad file")

    monkeypatch.setattr(document_cache, "extract_document", failing)
    for _ in range(2):
        try:
            document_cache.cached_extract(b"broken", "cv.pdf")
        except ValueError:
            pass
    assert len(calls) == 2


def test_uploaded_bytes_are_taken_once():
    document_cache.clear()
    document_cache.remember_upload("file-1", b"cv-bytes")

    assert document_cache.take_upload("file-1") == b"cv-bytes"
    assert document_cache.take_upload("file-1") is None


def test_upload_cache_is_bounded(monkeypatch):
    document_cache.clear()
    monkeypatch.setattr(document_cache, "_UPLOAD_MAX_BYTES", 10)
    document_cache.remember_upload("old", b"123456")
    document_cache.remember_upload("new", b"789012")

    assert document_cache.take_upload("old") is None
    assert document_cache.take_upload("new") == b"789012"
