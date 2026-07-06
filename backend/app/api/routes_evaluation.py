from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.evaluation.ragas_runner import EvaluationRunner
from app.schemas.evaluation import EvaluationRequest, EvaluationResponse

router = APIRouter()


@router.post("", response_model=EvaluationResponse)
async def run_evaluation(request: EvaluationRequest, db: Session = Depends(get_db)) -> EvaluationResponse:
    try:
        result = await EvaluationRunner().run(db=db, request=request)
        return EvaluationResponse(**result)
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
