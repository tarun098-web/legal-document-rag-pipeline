from dataclasses import dataclass
from typing import Any, TypedDict
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.groq_client import GroqClient
from app.core.config import settings
from app.db.models import QueryTrace, RetrievedChunk
from app.retrieval.embeddings import EmbeddingClient
from app.retrieval.vector_store import FaissVectorStore

try:
    from langgraph.graph import END, StateGraph
except Exception:  # pragma: no cover - lets tests run before dependencies are installed.
    END = None
    StateGraph = None


INSUFFICIENT_CONTEXT_ANSWER = (
    "I could not find enough support in the indexed legal documents to answer this question. "
    "Please upload a relevant document or ask a question that is covered by the indexed corpus."
)


@dataclass
class RagResult:
    trace_id: str
    answer: str
    status: str
    sources: list[dict]
    retrieved_context: list[dict]


class RagState(TypedDict, total=False):
    db: Session
    question: str
    top_k: int
    trace_id: str
    retrieved: list[dict]
    status: str
    answer: str
    sources: list[dict]
    retrieved_context: list[dict]


class LegalRagGraph:
    def __init__(self) -> None:
        self.embedder = EmbeddingClient()
        self.vector_store = FaissVectorStore()
        self.llm = GroqClient()
        self.workflow = self._build_workflow()

    async def run(self, db: Session, question: str, top_k: int) -> RagResult:
        state: RagState = {"db": db, "question": question, "top_k": top_k, "trace_id": uuid4().hex}
        if self.workflow is None:
            final_state = await self._run_linear(state)
        else:
            final_state = await self.workflow.ainvoke(state)
        return RagResult(
            trace_id=final_state["trace_id"],
            answer=final_state["answer"],
            status=final_state["status"],
            sources=final_state["sources"],
            retrieved_context=final_state["retrieved_context"],
        )

    def _build_workflow(self) -> Any | None:
        if StateGraph is None or END is None:
            return None

        workflow = StateGraph(RagState)
        workflow.add_node("retrieve", self._retrieve_node)
        workflow.add_node("validate", self._validate_node)
        workflow.add_node("generate", self._generate_node)
        workflow.add_node("persist", self._persist_node)
        workflow.set_entry_point("retrieve")
        workflow.add_edge("retrieve", "validate")
        workflow.add_conditional_edges(
            "validate",
            self._route_after_validation,
            {"generate": "generate", "persist": "persist"},
        )
        workflow.add_edge("generate", "persist")
        workflow.add_edge("persist", END)
        return workflow.compile()

    async def _run_linear(self, state: RagState) -> RagState:
        state.update(await self._retrieve_node(state))
        state.update(self._validate_node(state))
        if self._route_after_validation(state) == "generate":
            state.update(await self._generate_node(state))
        state.update(self._persist_node(state))
        return state

    async def _retrieve_node(self, state: RagState) -> RagState:
        question = state["question"]
        top_k = state["top_k"]
        query_vector = await self.embedder.embed_query(question)
        retrieved = self.vector_store.search(query_vector, top_k=top_k)
        return {"retrieved": retrieved}

    def _validate_node(self, state: RagState) -> RagState:
        return {"status": self._validate_context(state.get("retrieved", []))}

    async def _generate_node(self, state: RagState) -> RagState:
        answer = await self.llm.generate_answer(question=state["question"], contexts=state.get("retrieved", []))
        return {"answer": answer}

    def _persist_node(self, state: RagState) -> RagState:
        retrieved = state.get("retrieved", [])
        status = state["status"]
        answer = state.get("answer") or INSUFFICIENT_CONTEXT_ANSWER
        sources = [] if status == "insufficient_context" else self._format_sources(retrieved)
        retrieved_context = self._format_sources(retrieved)

        self._persist_trace(
            db=state["db"],
            trace_id=state["trace_id"],
            question=state["question"],
            answer=answer,
            status=status,
            top_k=state["top_k"],
            retrieved=retrieved,
        )
        return {"answer": answer, "sources": sources, "retrieved_context": retrieved_context}

    def _route_after_validation(self, state: RagState) -> str:
        if state.get("status") == "insufficient_context":
            return "persist"
        return "generate"

    def _validate_context(self, retrieved: list[dict]) -> str:
        if not retrieved:
            return "insufficient_context"
        best_score = max(item.get("score", 0.0) for item in retrieved)
        if best_score < settings.min_context_score:
            return "insufficient_context"
        return "answered"

    def _format_sources(self, retrieved: list[dict]) -> list[dict]:
        return [
            {
                "chunk_id": item["chunk_id"],
                "document_id": item["document_id"],
                "document": item["filename"],
                "page": item.get("page_number"),
                "score": round(float(item.get("score", 0.0)), 4),
                "snippet": item["text"][:500],
            }
            for item in retrieved
        ]

    def _persist_trace(
        self,
        db: Session,
        trace_id: str,
        question: str,
        answer: str,
        status: str,
        top_k: int,
        retrieved: list[dict],
    ) -> None:
        trace = QueryTrace(
            id=trace_id,
            question=question,
            answer=answer,
            status=status,
            top_k=top_k,
            model=settings.groq_model,
        )
        db.add(trace)
        for item in retrieved:
            db.add(
                RetrievedChunk(
                    trace_id=trace_id,
                    chunk_id=item["chunk_id"],
                    document_id=item["document_id"],
                    filename=item["filename"],
                    page_number=item.get("page_number"),
                    score=float(item.get("score", 0.0)),
                    snippet=item["text"][:800],
                )
            )
        db.commit()
