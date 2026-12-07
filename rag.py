"""Retrieval layer: local embeddings + Chroma vector store + thresholded top-k search."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

import config

# bge models expect this instruction in front of *queries* (not documents).
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class LocalEmbeddings(Embeddings):
    """LangChain Embeddings wrapper around FastEmbed (ONNX, CPU, no API key)."""

    def __init__(self, model_name: str = config.EMBED_MODEL):
        from fastembed import TextEmbedding

        self.model_name = model_name
        self._model = TextEmbedding(model_name=model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [v.tolist() for v in self._model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        prefix = BGE_QUERY_PREFIX if "bge" in self.model_name.lower() else ""
        return next(iter(self._model.embed([prefix + text]))).tolist()


@lru_cache(maxsize=1)
def get_embeddings() -> LocalEmbeddings:
    return LocalEmbeddings()


def get_vectorstore() -> Chroma:
    return Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(config.CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},  # relevance = 1 - cosine distance
    )


@dataclass
class RetrievedChunk:
    text: str
    score: float
    doc_name: str
    page: int
    page_end: int
    section: str
    authority: str
    chunk_id: str
    metadata: dict = field(default_factory=dict)

    @property
    def citation(self) -> str:
        pages = f"p.{self.page}" if self.page == self.page_end else f"p.{self.page}-{self.page_end}"
        return f"[{self.doc_name}, {pages}]"


class Retriever:
    """Top-k similarity search with a hard relevance threshold.

    Chunks scoring below the threshold are dropped. If nothing survives, the agent
    must answer "I don't know, please call your supervisor" instead of guessing.
    """

    def __init__(self, k: int = config.TOP_K, threshold: float = config.SIMILARITY_THRESHOLD):
        self.k = k
        self.threshold = threshold
        self.store = get_vectorstore()

    def search_all(self, query: str, k: int | None = None) -> list[RetrievedChunk]:
        """Top-k with scores, NO threshold (used for the debug panel and calibration)."""
        results = self.store.similarity_search_with_relevance_scores(query, k=k or self.k)
        out = []
        for doc, score in results:
            m = doc.metadata
            out.append(RetrievedChunk(
                text=doc.page_content, score=round(float(score), 4),
                doc_name=m.get("doc_name", "?"), page=int(m.get("page", 0)),
                page_end=int(m.get("page_end", m.get("page", 0))),
                section=m.get("section", ""), authority=m.get("authority", ""),
                chunk_id=m.get("chunk_id", ""), metadata=dict(m),
            ))
        return out

    def retrieve(self, query: str) -> tuple[list[RetrievedChunk], list[RetrievedChunk]]:
        """Returns (relevant_chunks_above_threshold, all_top_k_for_display)."""
        all_hits = self.search_all(query)
        relevant = [h for h in all_hits if h.score >= self.threshold]
        return relevant, all_hits


def format_context(chunks: list[RetrievedChunk]) -> str:
    """Render chunks for the LLM with the exact citation tag the model must copy."""
    blocks = []
    for i, c in enumerate(chunks, 1):
        blocks.append(
            f"<chunk id=\"{i}\" cite=\"{c.citation}\" authority=\"{c.authority}\" section=\"{c.section}\">\n"
            f"{c.text}\n</chunk>"
        )
    return "\n\n".join(blocks)
