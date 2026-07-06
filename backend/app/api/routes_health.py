from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.gemini_embedding_model
        if settings.embedding_provider.lower() == "gemini"
        else settings.huggingface_embedding_model,
        "llm_model": settings.groq_model,
    }
