from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    text: str
    page_number: int | None
    token_estimate: int


def chunk_pages(pages: list[dict], chunk_size: int, overlap: int) -> list[TextChunk]:
    if overlap >= chunk_size:
        raise ValueError("chunk overlap must be smaller than chunk size")

    chunks: list[TextChunk] = []
    chunk_index = 0
    for page in pages:
        text = page["text"]
        page_number = page.get("page_number")
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    TextChunk(
                        chunk_index=chunk_index,
                        text=chunk_text,
                        page_number=page_number,
                        token_estimate=max(1, len(chunk_text.split())),
                    )
                )
                chunk_index += 1
            if end == len(text):
                break
            start = max(0, end - overlap)
    return chunks
