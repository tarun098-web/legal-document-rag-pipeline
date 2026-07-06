from datetime import datetime

from pydantic import BaseModel

from app.schemas.query import SourceCitation


class QueryTraceSummary(BaseModel):
    id: str
    question: str
    answer: str
    status: str
    top_k: int
    model: str
    created_at: datetime

    model_config = {"from_attributes": True}


class QueryTraceDetail(QueryTraceSummary):
    retrievals: list[SourceCitation]
