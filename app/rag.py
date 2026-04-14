"""Lightweight RAG: embed PDF chunks with OpenAI and retrieve by cosine similarity."""
from __future__ import annotations

import math
import os
import re
from typing import List, Optional, Sequence, Tuple

from openai import OpenAI

_rag_chunks: List[str] = []
_rag_embeddings: List[List[float]] = []
_rag_error: Optional[str] = None
_rag_pdf_mtime: Optional[float] = None


def project_root() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def default_knowledge_pdf_path() -> str:
    return os.path.join(project_root(), "knowledge", "ClearEats_RAG_Knowledge_Base.pdf")


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _extract_pdf_text(path: str) -> str:
    from pypdf import PdfReader

    reader = PdfReader(path)
    parts: List[str] = []
    for page in reader.pages:
        t = page.extract_text() or ""
        parts.append(t)
    return "\n\n".join(parts)


def _chunk_text(text: str, max_chars: int = 900, overlap: int = 120) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: List[str] = []
    buf = ""
    for p in paras:
        if len(buf) + len(p) + 2 <= max_chars:
            buf = f"{buf} {p}".strip() if buf else p
        else:
            if buf:
                chunks.append(buf)
            if len(p) <= max_chars:
                buf = p
            else:
                for i in range(0, len(p), max_chars - overlap):
                    chunks.append(p[i : i + max_chars])
                buf = ""
    if buf:
        chunks.append(buf)
    return [c for c in chunks if len(c) >= 40]


def _embed_batch(client: OpenAI, model: str, inputs: List[str]) -> List[List[float]]:
    out: List[List[float]] = []
    batch = 64
    for i in range(0, len(inputs), batch):
        chunk = inputs[i : i + batch]
        resp = client.embeddings.create(model=model, input=chunk)
        for item in resp.data:
            out.append(list(item.embedding))
    return out


def load_or_refresh_index(
    client: OpenAI,
    pdf_path: str,
    embedding_model: str,
    force: bool = False,
) -> Tuple[bool, Optional[str]]:
    """Build in-memory chunk embeddings. Returns (success, error_message)."""
    global _rag_chunks, _rag_embeddings, _rag_error, _rag_pdf_mtime

    if not os.path.isfile(pdf_path):
        _rag_chunks = []
        _rag_embeddings = []
        _rag_error = f"Knowledge PDF not found: {pdf_path}"
        return False, _rag_error

    mtime = os.path.getmtime(pdf_path)
    if not force and _rag_embeddings and _rag_pdf_mtime == mtime and _rag_chunks:
        return True, None

    try:
        raw = _extract_pdf_text(pdf_path)
    except Exception as exc:
        _rag_error = f"Failed to read PDF: {exc}"
        _rag_chunks = []
        _rag_embeddings = []
        return False, _rag_error

    chunks = _chunk_text(raw)
    if not chunks:
        _rag_error = "PDF contained no extractable text for RAG."
        _rag_chunks = []
        _rag_embeddings = []
        return False, _rag_error

    try:
        embeddings = _embed_batch(client, embedding_model, chunks)
    except Exception as exc:
        _rag_error = f"Embedding error: {exc}"
        _rag_chunks = []
        _rag_embeddings = []
        return False, _rag_error

    _rag_chunks = chunks
    _rag_embeddings = embeddings
    _rag_pdf_mtime = mtime
    _rag_error = None
    return True, None


def retrieve_context(
    client: OpenAI,
    query: str,
    pdf_path: str,
    embedding_model: str,
    top_k: int = 5,
) -> Tuple[str, Optional[str]]:
    """
    Return a string of retrieved passages for the system prompt.
    Second value is a warning if RAG index is missing (still answer without RAG).
    """
    ok, err = load_or_refresh_index(client, pdf_path, embedding_model)
    if not ok or not _rag_embeddings:
        return "", err

    q_emb = _embed_batch(client, embedding_model, [query.strip()])[0]
    scored: List[Tuple[float, int]] = []
    for i, emb in enumerate(_rag_embeddings):
        scored.append((_cosine(q_emb, emb), i))
    scored.sort(key=lambda x: x[0], reverse=True)
    take = min(top_k, len(scored))
    idxs = [scored[j][1] for j in range(take)]
    passages = [_rag_chunks[i] for i in idxs]
    block = "\n\n---\n\n".join(passages)
    return block, None
