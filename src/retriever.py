import math
import re

from langchain_core.documents import Document

from .ingest import get_db

_CACHE = {}
_STOP = set("the a an of to in on for and or is are was were be by with as at from that this it its their your you our we can may will not no any all what how many much which who when where does do".split())


def clear_cache():
    """Called after the index is rebuilt."""
    _CACHE.clear()


def _flt(allowed):
    return {"department": allowed[0]} if len(allowed) == 1 else {"department": {"$in": allowed}}


def _tok(text):
    return [w for w in re.findall(r"[a-z0-9][a-z0-9.\-]*", text.lower()) if w not in _STOP]


def _chunks(db, allowed):
    key = tuple(sorted(allowed))
    if key not in _CACHE:
        got = db.get(where=_flt(allowed), include=["documents", "metadatas"])
        _CACHE[key] = list(zip(got["documents"], got["metadatas"]))
    return _CACHE[key]


def _keyword_rank(query, chunks, top=12, k1=1.5, b=0.75):
    """BM25 keyword ranking over the chunks the user is allowed to see."""
    q = set(_tok(query))
    if not q or not chunks:
        return []
    toks = [_tok(c[0]) for c in chunks]
    avg = sum(map(len, toks)) / len(toks) or 1
    n = len(chunks)
    df = {t: sum(1 for ts in toks if t in ts) for t in q}
    scored = []
    for i, ts in enumerate(toks):
        s = 0.0
        for t in q:
            f = ts.count(t)
            if f:
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(ts) / avg))
        if s > 0:
            scored.append((s, i))
    scored.sort(reverse=True)
    return [Document(page_content=chunks[i][0], metadata=chunks[i][1]) for _, i in scored[:top]]


def search(cfg, query: str, allowed: list[str]):
    """Hybrid search restricted to the departments in `allowed`.

    Meaning-based (vector) results and keyword (BM25) results are merged with reciprocal rank fusion.
    Both run only over chunks from the allowed departments, so chunks from other departments never
    reach the LLM prompt.
    """
    if not allowed:
        return []
    db = get_db(cfg)
    k = cfg["retrieval"]["top_k"]
    min_score = cfg["retrieval"].get("min_score", 0.05)
    try:
        pairs = db.similarity_search_with_relevance_scores(query, k=k, filter=_flt(allowed))
        vec = [d for d, score in pairs if score >= min_score]
    except Exception:
        vec = db.similarity_search(query, k=k, filter=_flt(allowed))
    try:
        kw = _keyword_rank(query, _chunks(db, allowed))
    except Exception:
        kw = []

    fused, docs = {}, {}
    for ranking in (vec, kw):
        for rank, d in enumerate(ranking):
            key = (d.metadata.get("source"), d.metadata.get("page"), d.page_content)
            fused[key] = fused.get(key, 0.0) + 1.0 / (60 + rank)
            docs.setdefault(key, d)
    return [docs[key] for key in sorted(fused, key=fused.get, reverse=True)[:k]]
