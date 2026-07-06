from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3)
    top_k: int = Field(default=5, ge=1, le=12)


class SourceCitation(BaseModel):
    chunk_id: str
    document_id: str
    document: str
    page: int | None
    score: float
    snippet: str


class QueryResponse(BaseModel):
    trace_id: str
    answer: str
    status: str
    sources: list[SourceCitation]
    retrieved_context: list[SourceCitation]
