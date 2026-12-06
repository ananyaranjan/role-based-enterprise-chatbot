"""Reads files from data/<department>/, chunks them, embeds them, stores in Chroma.

Every chunk is tagged with metadata['department'] - that tag is what the
role-based filter in retriever.py checks against.
"""
import hashlib
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import ROOT, data_path, discover_departments

COLLECTION = "company_docs"
SUPPORTED = {".pdf", ".md", ".txt"}


@lru_cache(maxsize=1)
def get_embeddings(model_name: str):
    enc = {"normalize_embeddings": True}
    try:  # use the already-downloaded model without contacting the internet (much faster start)
        return HuggingFaceEmbeddings(model_name=model_name, model_kwargs={"local_files_only": True}, encode_kwargs=enc)
    except Exception:  # first run: download it
        return HuggingFaceEmbeddings(model_name=model_name, encode_kwargs=enc)


_DB = None


def get_db(cfg) -> Chroma:
    """One shared vector-store handle, so each question does not reopen the database."""
    global _DB
    if _DB is None:
        _DB = Chroma(
            collection_name=COLLECTION,
            embedding_function=get_embeddings(cfg["models"]["embedding"]),
            persist_directory=str(ROOT / cfg["paths"]["vector_dir"]),
            collection_metadata={"hnsw:space": "cosine"},
        )
    return _DB


def index_exists(cfg) -> bool:
    try:
        return get_db(cfg)._collection.count() > 0
    except Exception:
        return False


def _fp_path(cfg):
    return ROOT / cfg["paths"]["vector_dir"] / "data_fingerprint.txt"


def data_fingerprint(cfg) -> str:
    """A hash of every document's name and content, used to notice when files were added, changed or removed."""
    h = hashlib.sha1()
    for dept in discover_departments(cfg):
        base = data_path(cfg) / dept
        for f in sorted(base.rglob("*")):
            if f.is_file() and f.suffix.lower() in SUPPORTED:
                h.update(f"{dept}/{f.relative_to(base).as_posix()}".encode())
                h.update(f.read_bytes())
    return h.hexdigest()


def index_is_current(cfg) -> bool:
    """True when an index exists and was built from exactly the documents that are on disk now."""
    try:
        return index_exists(cfg) and _fp_path(cfg).read_text().strip() == data_fingerprint(cfg)
    except Exception:
        return False


def _load_file(path, dept):
    is_pdf = path.suffix.lower() == ".pdf"
    docs = PyPDFLoader(str(path)).load() if is_pdf else TextLoader(str(path), encoding="utf-8").load()
    for d in docs:
        d.metadata = {
            "department": dept,
            "source": path.name,
            "page": (d.metadata.get("page", 0) + 1) if is_pdf else 0,
        }
    return docs


def build_index(cfg) -> dict:
    """Wipes and rebuilds the index. Returns {department: chunk_count}."""
    fingerprint = data_fingerprint(cfg)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=cfg["retrieval"]["chunk_size"],
        chunk_overlap=cfg["retrieval"]["chunk_overlap"],
    )
    chunks, counts = [], {}
    for dept in discover_departments(cfg):
        folder = data_path(cfg) / dept
        n = 0
        for f in sorted(folder.rglob("*")):
            if f.is_file() and f.suffix.lower() in SUPPORTED:
                pieces = splitter.split_documents(_load_file(f, dept))
                chunks.extend(pieces)
                n += len(pieces)
        counts[dept] = n

    global _DB
    try:
        get_db(cfg).delete_collection()
    except Exception:
        pass
    _DB = None
    db = get_db(cfg)
    if chunks:
        db.add_documents(chunks)
    from . import retriever

    retriever.clear_cache()
    _fp_path(cfg).parent.mkdir(parents=True, exist_ok=True)
    _fp_path(cfg).write_text(fingerprint)
    return counts
