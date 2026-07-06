# Architecture

## Backend Components

- `api`: FastAPI route modules.
- `core`: settings and runtime configuration.
- `db`: SQLAlchemy models and session management.
- `ingestion`: document text extraction and chunking.
- `retrieval`: Hugging Face embeddings and FAISS vector storage.
- `agents`: query orchestration and LLM generation.
- `evaluation`: RAGAS integration.

## Query Flow

1. The frontend sends a legal question to `/api/query`.
2. The backend embeds the query using the Hugging Face Inference API.
3. FAISS returns the top matching chunks.
4. The context validator checks whether retrieval is strong enough.
5. Groq Llama 3.1 8B Instant generates an answer using only retrieved context.
6. Citations are attached from chunk metadata.
7. The full trace is stored in SQLite.

## Grounding Rules

- Answers must be based only on retrieved context.
- If context is weak, the system returns an insufficient-evidence answer.
- Every cited source includes document name, page number when available, chunk id, similarity score, and snippet.
