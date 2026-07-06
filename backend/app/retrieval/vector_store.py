import json

import numpy as np

from app.core.config import settings


class FaissVectorStore:
    def __init__(self) -> None:
        self.index_path = settings.resolved_faiss_index_path
        self.metadata_path = settings.resolved_faiss_metadata_path

    def add(self, vectors: np.ndarray, metadata: list[dict]) -> None:
        if len(vectors) != len(metadata):
            raise ValueError("vectors and metadata length mismatch")
        if len(vectors) == 0:
            return

        import faiss

        index = self._load_index(vectors.shape[1])
        index.add(vectors.astype("float32"))

        existing_metadata = self._load_metadata()
        existing_metadata.extend(metadata)

        faiss.write_index(index, str(self.index_path))
        self.metadata_path.write_text(json.dumps(existing_metadata, indent=2), encoding="utf-8")

    def search(self, query_vector: np.ndarray, top_k: int) -> list[dict]:
        import faiss

        if not self.index_path.exists() or not self.metadata_path.exists():
            return []

        index = faiss.read_index(str(self.index_path))
        metadata = self._load_metadata()
        if index.ntotal == 0:
            return []

        scores, indices = index.search(query_vector.astype("float32"), top_k)
        results = []
        for score, idx in zip(scores[0], indices[0], strict=False):
            if idx < 0 or idx >= len(metadata):
                continue
            item = dict(metadata[idx])
            item["score"] = float(score)
            results.append(item)
        return results

    def _load_index(self, dimensions: int):
        import faiss

        if self.index_path.exists():
            return faiss.read_index(str(self.index_path))
        return faiss.IndexFlatIP(dimensions)

    def _load_metadata(self) -> list[dict]:
        if not self.metadata_path.exists():
            return []
        return json.loads(self.metadata_path.read_text(encoding="utf-8"))
