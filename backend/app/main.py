from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_audit import router as audit_router
from app.api.routes_documents import router as documents_router
from app.api.routes_evaluation import router as evaluation_router
from app.api.routes_health import router as health_router
from app.api.routes_query import router as query_router
from app.core.config import settings
from app.db.database import init_db


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Legal document RAG pipeline with grounded answers, citations, and audit logging.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup() -> None:
        settings.ensure_runtime_directories()
        init_db()

    app.include_router(health_router, prefix="/api", tags=["health"])
    app.include_router(documents_router, prefix="/api/documents", tags=["documents"])
    app.include_router(query_router, prefix="/api/query", tags=["query"])
    app.include_router(audit_router, prefix="/api/audit", tags=["audit"])
    app.include_router(evaluation_router, prefix="/api/evaluate", tags=["evaluation"])
    return app


app = create_app()
