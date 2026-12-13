"""Chroma store over the corpus, embedded with bge-m3 through Ollama (CPU, to keep the GPU free for the chat model)."""
from __future__ import annotations

import os
from functools import lru_cache

from rul.config import CHROMA_DIR, load_yaml

COLLECTION = "rul_docs"


def get_embeddings():
    from langchain_ollama import OllamaEmbeddings

    kw = dict(model=os.getenv("OLLAMA_EMBED_MODEL") or load_yaml("agent.yaml")["embed_model"],
              base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    try:
        return OllamaEmbeddings(**kw, num_gpu=0)
    except Exception:                                         # noqa: BLE001  (older package without num_gpu)
        return OllamaEmbeddings(**kw)


def make_store():
    from langchain_chroma import Chroma

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return Chroma(collection_name=COLLECTION, embedding_function=get_embeddings(),
                  persist_directory=str(CHROMA_DIR), collection_metadata={"hnsw:space": "cosine"})


@lru_cache(maxsize=1)
def get_store():
    return make_store()


def citation(meta: dict) -> str:
    title = meta.get("title", "unknown")
    page = meta.get("page", -1)
    text = f"{title}, p. {page}" if isinstance(page, int) and page > 0 else title
    if meta.get("is_synthetic") and "synthetic" not in title.lower():
        text += " (synthetic example)"
    return text

def search(query: str, k: int | None = None, doc_types: list[str] | None = None,
           min_score: float | None = None) -> list[dict]:
    cfg = load_yaml("agent.yaml")
    k = k or cfg.get("retrieval_k", 4)
    min_score = cfg.get("min_score", 0.35) if min_score is None else min_score
    flt = {"doc_type": {"$in": doc_types}} if doc_types else None
    hits = []
    for doc, dist in get_store().similarity_search_with_score(query, k=k, filter=flt):
        score = 1.0 - float(dist)                             # cosine distance -> similarity
        if score < min_score:
            continue
        m = doc.metadata
        hits.append({"text": doc.page_content, "title": m.get("title"), "source": m.get("source"),
                     "page": m.get("page", -1), "doc_type": m.get("doc_type"),
                     "is_synthetic": bool(m.get("is_synthetic")), "score": score, "citation": citation(m)})
    return hits