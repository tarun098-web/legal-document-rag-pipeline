from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "Legal Document RAG Pipeline"
    environment: str = "development"
    embedding_provider: str = "gemini"
    huggingface_api_key: str = ""
    huggingface_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    gemini_api_key: str = ""
    gemini_embedding_model: str = "gemini-embedding-001"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    chunk_size: int = 900
    chunk_overlap: int = 180
    default_top_k: int = 5
    min_context_score: float = 0.18
    database_url: str = "sqlite:///audit_logs/audit.db"
    faiss_index_path: str = "vector_store/legal_docs.faiss"
    faiss_metadata_path: str = "vector_store/legal_docs_metadata.json"
    upload_dir: str = "data/uploads"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"])

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    def resolve_path(self, value: str) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        return (PROJECT_ROOT / path).resolve()

    @property
    def resolved_upload_dir(self) -> Path:
        return self.resolve_path(self.upload_dir)

    @property
    def resolved_faiss_index_path(self) -> Path:
        return self.resolve_path(self.faiss_index_path)

    @property
    def resolved_faiss_metadata_path(self) -> Path:
        return self.resolve_path(self.faiss_metadata_path)

    @property
    def resolved_database_url(self) -> str:
        if not self.database_url.startswith("sqlite:///"):
            return self.database_url
        sqlite_path = self.database_url.replace("sqlite:///", "", 1)
        return f"sqlite:///{self.resolve_path(sqlite_path).as_posix()}"

    def ensure_runtime_directories(self) -> None:
        self.resolved_upload_dir.mkdir(parents=True, exist_ok=True)
        self.resolved_faiss_index_path.parent.mkdir(parents=True, exist_ok=True)
        self.resolved_faiss_metadata_path.parent.mkdir(parents=True, exist_ok=True)
        if self.resolved_database_url.startswith("sqlite:///"):
            db_path = Path(self.resolved_database_url.replace("sqlite:///", "", 1))
            db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
