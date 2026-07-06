from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Chunk, Document
from app.ingestion.chunker import chunk_pages
from app.ingestion.document_loader import extract_text
from app.retrieval.embeddings import EmbeddingClient
from app.retrieval.vector_store import FaissVectorStore


class DocumentService:
    def __init__(self) -> None:
        self.embedder = EmbeddingClient()
        self.vector_store = FaissVectorStore()

    async def ingest(self, db: Session, upload: UploadFile) -> Document:
        document_id = uuid4().hex
        filename = Path(upload.filename or f"{document_id}.txt").name
        destination = settings.resolved_upload_dir / f"{document_id}_{filename}"
        content = await upload.read()
        destination.write_bytes(content)

        pages = extract_text(destination)
        chunks = chunk_pages(pages, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
        if not chunks:
            raise ValueError("No extractable text found in document.")

        document = Document(
            id=document_id,
            filename=filename,
            content_type=upload.content_type or "application/octet-stream",
            source_path=str(destination),
            status="indexed",
            chunk_count=len(chunks),
        )
        db.add(document)

        chunk_rows: list[Chunk] = []
        metadata: list[dict] = []
        for chunk in chunks:
            chunk_id = uuid4().hex
            chunk_rows.append(
                Chunk(
                    id=chunk_id,
                    document_id=document_id,
                    chunk_index=chunk.chunk_index,
                    page_number=chunk.page_number,
                    text=chunk.text,
                    token_estimate=chunk.token_estimate,
                )
            )
            metadata.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "filename": filename,
                    "page_number": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                }
            )
        db.add_all(chunk_rows)

        vectors = await self.embedder.embed_documents([chunk.text for chunk in chunks])
        self.vector_store.add(vectors, metadata)
        db.commit()
        db.refresh(document)
        return document
