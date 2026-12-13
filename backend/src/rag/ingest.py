"""python -m rag.ingest : chunk the corpus (PDF by page, md/txt whole), embed with bge-m3, write to Chroma."""
from __future__ import annotations

import argparse
import hashlib
import re

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from rag.retriever import COLLECTION, make_store
from rul.config import CORPUS_DIR

_TYPES = {"nasa": "reference", "model_cards": "model_card", "sops_synthetic": "sop"}


def _title(path) -> str:
    stem = re.sub(r"^[0-9a-f]{8}-", "", path.stem)
    if "damage_propagation" in stem.lower():
        return "Saxena et al. 2008, Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation"
    return stem.replace("_", " ").strip()


def load_documents() -> list[Document]:
    docs: list[Document] = []
    for path in sorted(CORPUS_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".pdf", ".md", ".txt"):
            continue
        folder = path.relative_to(CORPUS_DIR).parts[0]
        base = {"source": path.name, "title": _title(path), "doc_type": _TYPES.get(folder, "other"),
                "is_synthetic": folder == "sops_synthetic"}
        if path.suffix.lower() == ".pdf":
            for i, page in enumerate(PdfReader(str(path)).pages):
                text = (page.extract_text() or "").strip()
                if text:
                    docs.append(Document(page_content=text, metadata={**base, "page": i + 1}))
        else:
            text = path.read_text(encoding="utf-8", errors="ignore")
            heading = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), None)
            docs.append(Document(page_content=text,
                                 metadata={**base, "title": heading or base["title"], "page": -1}))
    return docs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true", help="do not rebuild the collection from scratch")
    args = ap.parse_args()
    docs = load_documents()
    if not docs:
        raise SystemExit(f"no documents under {CORPUS_DIR}")
    chunks = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150).split_documents(docs)
    ids = [hashlib.sha1(f"{c.metadata['source']}|{c.metadata['page']}|{i}".encode()).hexdigest()
           for i, c in enumerate(chunks)]
    if not args.keep:
        make_store().delete_collection()
    store = make_store()
    for i in range(0, len(chunks), 32):
        store.add_documents(chunks[i:i + 32], ids=ids[i:i + 32])
    by_type: dict[str, int] = {}
    for c in chunks:
        by_type[c.metadata["doc_type"]] = by_type.get(c.metadata["doc_type"], 0) + 1
    print(f"ingested {len(chunks)} chunks from {len(docs)} pages/files into '{COLLECTION}': {by_type}")


if __name__ == "__main__":
    main()