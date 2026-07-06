# Legal Document RAG Pipeline

An end-to-end legal document retrieval augmented generation system built with FastAPI, LangGraph, FAISS, SQLite, Gemini embeddings, Groq Llama 3.1 8B Instant, RAGAS evaluation, and a React frontend.

The system ingests legal documents, chunks them with traceable metadata, embeds them into a FAISS vector index, retrieves grounded context for user questions, generates source-cited answers, and records every query in an audit log.

## Demo Preview

![Legal Document RAG dashboard showing a grounded answer with source citation](docs/assets/demo-preview.png)

## Why This Project Matters

Legal RAG systems fail when retrieval is weak, generated answers are not grounded, or traces are missing. This project is designed around those production concerns:

- Source-cited answers with retrieved snippets.
- Context validation before generation.
- Full SQLite audit trail for ingestion and query events.
- Provider boundaries for embeddings and LLMs, with Gemini as the default embedding provider and Hugging Face as an optional fallback.
- RAGAS-based evaluation for faithfulness, answer relevance, and context precision.
- A polished React interface for upload, querying, audit inspection, and evaluation.

## Architecture

```text
React Frontend
  -> FastAPI API
    -> Document Ingestion
      -> Text Extraction
      -> Chunking + Metadata
      -> Gemini Embeddings
      -> FAISS Vector Store
      -> SQLite Audit Log
    -> Query Pipeline
      -> Query Embedding
      -> FAISS Retrieval
      -> Context Validation
      -> Groq Llama 3.1 8B Answer Generation
      -> Citation Formatting
      -> SQLite Trace Log
    -> RAGAS Evaluation
```

## Repository Layout

```text
backend/       FastAPI app, RAG pipeline, persistence, tests
frontend/      React + Vite + TypeScript app
data/          Local sample and uploaded documents
vector_store/  FAISS index and vector metadata
audit_logs/    SQLite database
docs/          Architecture and API notes
```

## Quick Start

### 1. Configure environment

Copy `.env.example` to `.env` and fill in:

```env
HUGGINGFACE_API_KEY=...
GEMINI_API_KEY=...
GROQ_API_KEY=...
EMBEDDING_PROVIDER=gemini
```

Gemini is the default embedding provider. Hugging Face is still supported by setting `EMBEDDING_PROVIDER=huggingface`, but the Hugging Face token must include permission to call **Inference Providers**.

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

FastAPI will run at `http://localhost:8000`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

React will run at `http://localhost:5173`.

## API Highlights

- `POST /api/documents/ingest` uploads and indexes a document.
- `GET /api/documents` lists indexed documents.
- `POST /api/query` asks a grounded legal question.
- `GET /api/audit/queries` lists query traces.
- `POST /api/evaluate` runs evaluation cases.
- `GET /api/health` checks service readiness.

## Safety Note

This project is for legal document analysis and retrieval assistance. It does not provide legal advice. Generated answers should be reviewed by a qualified legal professional.

## Resume Summary

Built a full-stack agentic Legal Document RAG system with FastAPI, LangGraph, FAISS, Hugging Face embeddings, Groq Llama 3.1, SQLite traceability, RAGAS evaluation, and a React dashboard for document ingestion, grounded Q&A, source citation, and audit inspection.
