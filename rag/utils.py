"""Utility helpers for the DocMind RAG package."""

from rag.config import redact_api_key


def safe_error_message(error):
    return redact_api_key(error)
