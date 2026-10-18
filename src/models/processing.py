from enum import StrEnum

from pydantic import BaseModel, Field

from src.models.classification import DocumentClassification
from src.models.document import DocumentSecurity


class ProcessingSourceType(StrEnum):
    CV = "cv"
    JD = "jd"
    KNOWLEDGE = "knowledge"


class ProcessDocumentRequest(BaseModel):
    embed: bool = False
    force: bool = False


class DocumentProcessingResponse(BaseModel):
    timings_seconds: dict[str, float] = Field(default_factory=dict)
    security: DocumentSecurity = Field(default_factory=DocumentSecurity)
    source_id: str
    source_type: ProcessingSourceType
    status: str = "READY"
    structured_id: str
    revision: int = Field(ge=1)
    chunk_count: int = Field(ge=0)
    embedded_chunk_count: int = Field(default=0, ge=0)
    classification: DocumentClassification | None = None


class KnowledgeIngestRequest(BaseModel):
    source_uri: str = Field(min_length=1, max_length=2000)
    content: str = Field(min_length=50, max_length=500_000)
    embed: bool = False


class RAGSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    limit: int = Field(default=5, ge=1, le=20)
    source_type: ProcessingSourceType | None = None
    minimum_similarity: float = Field(default=0.0, ge=-1.0, le=1.0)


class RetrievedChunk(BaseModel):
    chunk_id: str
    source_type: ProcessingSourceType
    source_id: str
    content: str
    locator: dict
    similarity: float = Field(ge=-1.0, le=1.0)


class RAGSearchResponse(BaseModel):
    query: str
    model: str
    results: list[RetrievedChunk] = Field(default_factory=list)


class RAGAnswerResponse(BaseModel):
    query: str
    answer: str
    model: str
    sources: list[RetrievedChunk] = Field(default_factory=list)
