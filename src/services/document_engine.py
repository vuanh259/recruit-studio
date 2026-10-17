"""Document & RAG integration boundary for the connected upload workflow.

Adapters return extracted source text and structured JSON. Storage, CV revisions,
processing status and transactions remain owned by document_processing.
"""
from typing import Protocol


class DocumentEngine(Protocol):
    version: str
    model: str

    def extract(self, content: bytes, mime: str) -> str: ...
    def structure(self, text: str, known_skills: list[str]) -> dict: ...


class TextDocumentEngine:
    version = "text-extraction-v4-layout-quality"
    model = "deterministic"

    def extract(self, content, mime):
        from src.services.document_processing import extract_text
        reports = []
        text = extract_text(content, mime, security_out=reports)
        self.security = reports[0]
        return text

    def structure(self, text, known_skills):
        from src.services.candidate_identity import resolve_candidate_name
        from src.services.document_processing import contains
        return {
            "personal_info": {"full_name": resolve_candidate_name(text)},
            "skills": [skill for skill in known_skills if contains(text, skill)],
        }


def get_document_engine() -> DocumentEngine:
    return TextDocumentEngine()
