from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.database import get_db
from app.db.models import QueryTrace
from app.schemas.audit import QueryTraceDetail, QueryTraceSummary
from app.schemas.query import SourceCitation

router = APIRouter()


@router.get("/queries", response_model=list[QueryTraceSummary])
def list_query_traces(db: Session = Depends(get_db)) -> list[QueryTrace]:
    statement = select(QueryTrace).order_by(QueryTrace.created_at.desc()).limit(50)
    return list(db.scalars(statement))


@router.get("/queries/{trace_id}", response_model=QueryTraceDetail)
def get_query_trace(trace_id: str, db: Session = Depends(get_db)) -> QueryTraceDetail:
    statement = select(QueryTrace).options(selectinload(QueryTrace.retrievals)).where(QueryTrace.id == trace_id)
    trace = db.scalar(statement)
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found.")
    return QueryTraceDetail(
        id=trace.id,
        question=trace.question,
        answer=trace.answer,
        status=trace.status,
        top_k=trace.top_k,
        model=trace.model,
        created_at=trace.created_at,
        retrievals=[
            SourceCitation(
                chunk_id=item.chunk_id,
                document_id=item.document_id,
                document=item.filename,
                page=item.page_number,
                score=item.score,
                snippet=item.snippet,
            )
            for item in trace.retrievals
        ],
    )
