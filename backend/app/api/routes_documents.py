from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Document
from app.schemas.documents import DocumentRead, IngestionResponse
from app.services.document_service import DocumentService

router = APIRouter()


@router.post("/ingest", response_model=IngestionResponse)
async def ingest_document(file: UploadFile = File(...), db: Session = Depends(get_db)) -> IngestionResponse:
    try:
        document = await DocumentService().ingest(db=db, upload=file)
        return IngestionResponse(document=document, message="Document indexed successfully.")
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[DocumentRead])
def list_documents(db: Session = Depends(get_db)) -> list[Document]:
    return list(db.scalars(select(Document).order_by(Document.created_at.desc())))
