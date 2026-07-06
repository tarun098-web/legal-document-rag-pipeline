from app.agents.rag_graph import LegalRagGraph


def test_context_validation_requires_retrieved_chunks() -> None:
    graph = LegalRagGraph()

    assert graph._validate_context([]) == "insufficient_context"


def test_source_formatting_uses_legal_metadata() -> None:
    graph = LegalRagGraph()
    sources = graph._format_sources(
        [
            {
                "chunk_id": "c1",
                "document_id": "d1",
                "filename": "contract.pdf",
                "page_number": 4,
                "score": 0.77,
                "text": "Either party may terminate...",
            }
        ]
    )

    assert sources[0]["document"] == "contract.pdf"
    assert sources[0]["page"] == 4
