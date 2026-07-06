import asyncio

import httpx
import numpy as np

from app.core.config import settings


class HuggingFaceEmbeddingClient:
    def __init__(self) -> None:
        self.model = settings.huggingface_embedding_model
        self.api_key = settings.huggingface_api_key
        self.endpoint = f"https://api-inference.huggingface.co/pipeline/feature-extraction/{self.model}"

    async def embed_texts(self, texts: list[str]) -> np.ndarray:
        if not self.api_key:
            raise RuntimeError("HUGGINGFACE_API_KEY is not configured.")
        if not texts:
            return np.empty((0, 0), dtype="float32")

        client_error: Exception | None = None
        try:
            return await asyncio.to_thread(self._embed_with_huggingface_client, texts)
        except Exception as exc:
            # Keep the direct HTTP fallback for older Hugging Face deployments.
            client_error = exc

        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {"inputs": texts, "options": {"wait_for_model": True}}
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(self.endpoint, headers=headers, json=payload)
                response.raise_for_status()
            vectors = _coerce_embedding_response(response.json())
            return _normalize(np.asarray(vectors, dtype="float32"))
        except Exception as direct_error:
            raise RuntimeError(
                f"Hugging Face embedding request failed. Provider client error: {client_error}. "
                f"Direct API fallback error: {direct_error}."
            ) from direct_error

    def _embed_with_huggingface_client(self, texts: list[str]) -> np.ndarray:
        from huggingface_hub import InferenceClient

        client = InferenceClient(provider="hf-inference", api_key=self.api_key)
        vectors = client.feature_extraction(texts, model=self.model)
        return _normalize(np.asarray(vectors, dtype="float32"))


class GeminiEmbeddingClient:
    def __init__(self) -> None:
        self.api_key = settings.gemini_api_key
        self.model = settings.gemini_embedding_model
        self.endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:embedContent"

    async def embed_texts(self, texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> np.ndarray:
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        if not texts:
            return np.empty((0, 0), dtype="float32")

        async with httpx.AsyncClient(timeout=60) as client:
            vectors = []
            for text in texts:
                payload = {
                    "taskType": task_type,
                    "content": {"parts": [{"text": text}]},
                }
                response = await client.post(
                    self.endpoint,
                    headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                values = data.get("embedding", {}).get("values")
                if not values:
                    raise ValueError("Unexpected Gemini embedding response.")
                vectors.append(values)
        return _normalize(np.asarray(vectors, dtype="float32"))


class EmbeddingClient:
    def __init__(self) -> None:
        provider = settings.embedding_provider.lower().strip()
        self.provider = provider
        if provider == "gemini":
            self.client = GeminiEmbeddingClient()
        elif provider in {"huggingface", "hf"}:
            self.client = HuggingFaceEmbeddingClient()
        else:
            raise ValueError(f"Unsupported embedding provider: {settings.embedding_provider}")

    async def embed_documents(self, texts: list[str]) -> np.ndarray:
        if isinstance(self.client, GeminiEmbeddingClient):
            return await self.client.embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")
        return await self.client.embed_texts(texts)

    async def embed_query(self, text: str) -> np.ndarray:
        if isinstance(self.client, GeminiEmbeddingClient):
            return await self.client.embed_texts([text], task_type="RETRIEVAL_QUERY")
        return await self.client.embed_texts([text])


def _coerce_embedding_response(payload: object) -> list[list[float]]:
    if not isinstance(payload, list):
        raise ValueError("Unexpected Hugging Face embedding response.")
    if not payload:
        return []
    first = payload[0]
    if isinstance(first, (int, float)):
        return [payload]  # type: ignore[list-item]
    if isinstance(first, list) and first and isinstance(first[0], (int, float)):
        return payload  # type: ignore[return-value]
    if isinstance(first, list):
        pooled = []
        for item in payload:
            array = np.asarray(item, dtype="float32")
            pooled.append(array.mean(axis=0).tolist())
        return pooled
    raise ValueError("Unexpected Hugging Face embedding shape.")


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return vectors / norms
