from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.rag_graph import LegalRagGraph
from app.db.database import get_db
from app.schemas.query import QueryRequest, QueryResponse

router = APIRouter()


@router.post("", response_model=QueryResponse)
async def query_documents(request: QueryRequest, db: Session = Depends(get_db)) -> QueryResponse:
    try:
        result = await LegalRagGraph().run(db=db, question=request.question, top_k=request.top_k)
        return QueryResponse(
            trace_id=result.trace_id,
            answer=result.answer,
            status=result.status,
            sources=result.sources,
            retrieved_context=result.retrieved_context,
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
