"""Utility helpers for the DocMind RAG package."""

import logging
from pathlib import Path
import shutil

from rag.config import BASE_DIR, redact_api_key

_logger = logging.getLogger(__name__)


def safe_error_message(error):
    return redact_api_key(error)


def format_file_size(size_in_bytes: int) -> str:
    """Format bytes into readable KB/MB representation."""
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    if size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    return f"{size_in_bytes / (1024 * 1024):.1f} MB"


def get_indexed_stats(vector_store):
    """Inspect indexed documents and chunks from the FAISS docstore.

    Returns ``(doc_count, chunk_count, filenames, error_message)`` so callers
    can distinguish an empty/unloaded index from a damaged or unreadable store.
    """
    if vector_store is None:
        return 0, 0, [], None

    try:
        docstore = getattr(vector_store, "docstore", None)
        index_to_docstore_id = getattr(vector_store, "index_to_docstore_id", None)
        if docstore is None or not isinstance(index_to_docstore_id, dict):
            message = "Vector store metadata is incomplete or damaged."
            _logger.warning("Knowledge base inspection failed: %s", message)
            return 0, 0, [], message

        total_chunks = len(index_to_docstore_id)
        unique_sources = set()

        for doc_id in index_to_docstore_id.values():
            doc = docstore.search(doc_id)
            if doc is None:
                continue
            metadata = getattr(doc, "metadata", None)
            if isinstance(metadata, dict):
                src = metadata.get("source")
                if src:
                    unique_sources.add(src)

        return len(unique_sources), total_chunks, sorted(unique_sources), None
    except Exception as exc:
        sanitized = safe_error_message(exc)
        _logger.warning("Knowledge base inspection failed: %s", sanitized)
        return 0, 0, [], f"Could not inspect index metadata: {sanitized}"


def safe_reset_vector_store(vector_store_dir: Path, base_dir: Path = BASE_DIR) -> bool:
    """Safely delete only a model-specific directory inside ``<base_dir>/vector_store``.

    Returns True if a directory was removed, False if it did not exist.
    Raises ValueError if ``vector_store_dir`` resolves outside the expected parent.
    """
    resolved_base = Path(base_dir).resolve()
    vector_store_root = (resolved_base / "vector_store").resolve()
    resolved_target = Path(vector_store_dir).resolve()

    if resolved_target == resolved_base or resolved_target == vector_store_root:
        raise ValueError(
            "Refusing to delete project root or vector_store root directory."
        )
    if vector_store_root not in resolved_target.parents:
        raise ValueError(
            "Refusing to delete a directory outside the configured vector_store root."
        )

    if not resolved_target.exists():
        return False

    shutil.rmtree(resolved_target)
    return True


def find_citation_snippet(src: str, chunk_previews: list[dict], max_len: int = 280) -> str:
    """Return a clean excerpt matching an exact citation label (with source fallback)."""
    for item in chunk_previews:
        if item.get("citation") == src:
            text = item.get("content", "")
            return f"{text[:max_len]}..." if len(text) > max_len else text
    for item in chunk_previews:
        if item.get("source") == src:
            text = item.get("content", "")
            return f"{text[:max_len]}..." if len(text) > max_len else text
    return ""
