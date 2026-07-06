from app.ingestion.chunker import chunk_pages


def test_chunk_pages_preserves_page_metadata() -> None:
    pages = [{"page_number": 3, "text": "A" * 120}]

    chunks = chunk_pages(pages, chunk_size=50, overlap=10)

    assert len(chunks) == 3
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert chunks[0].chunk_index == 0


def test_chunk_pages_rejects_invalid_overlap() -> None:
    pages = [{"page_number": None, "text": "Agreement text"}]

    try:
        chunk_pages(pages, chunk_size=10, overlap=10)
    except ValueError as exc:
        assert "overlap" in str(exc)
    else:
        raise AssertionError("Expected invalid overlap to raise ValueError")
