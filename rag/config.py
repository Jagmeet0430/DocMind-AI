from pathlib import Path
import logging
import os
import re
from dotenv import dotenv_values, load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

_API_KEY_NAMES = ("GEMINI_API_KEY", "GOOGLE_API_KEY")
_DOTENV_VALUES = dotenv_values(dotenv_path=ENV_PATH, encoding="utf-8-sig")
load_dotenv(dotenv_path=ENV_PATH, override=False, encoding="utf-8-sig")


def _configured_value(name, default):
    for values in (_DOTENV_VALUES, os.environ):
        value = values.get(name)
        if value is not None:
            return str(value).strip()
    return default


PRIMARY_MODEL = _configured_value(
    "GEMINI_PRIMARY_MODEL", "gemini-3.8-flash"
) or "gemini-3.8-flash"
FALLBACK_MODEL = _configured_value(
    "GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite"
) or None
MODEL_NAME = PRIMARY_MODEL
EMBEDDING_MODEL = _configured_value(
    "GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"
) or "gemini-embedding-001"
VECTOR_STORE_DIR = BASE_DIR / "vector_store" / EMBEDDING_MODEL
_logger = logging.getLogger(__name__)


def _find_api_key():
    for source, values in (
        (".env", _DOTENV_VALUES),
        ("process environment", os.environ),
    ):
        for name in _API_KEY_NAMES:
            value = values.get(name)
            if value:
                return str(value), name, source
    return None, None, None


def get_api_key():
    api_key, name, source = _find_api_key()
    if not api_key:
        raise RuntimeError(
            "Gemini API key is missing. Set GEMINI_API_KEY or GOOGLE_API_KEY "
            "in the project .env file or your environment."
        )
    if api_key != api_key.strip() or any(char.isspace() for char in api_key):
        raise RuntimeError(
            f"{name} in {source} contains whitespace. Remove spaces/newlines "
            "from the API key."
        )
    if any(char in api_key for char in ("'", '"')):
        raise RuntimeError(
            f"{name} in {source} contains quote characters. Remove literal "
            "quotes from the API key value."
        )
    _logger.info(
        "Using Gemini credential from %s (%s); credential value omitted.",
        source,
        name,
    )
    return api_key


def _raw_dotenv_value(name):
    if not ENV_PATH.exists():
        return None
    for line in ENV_PATH.read_text(encoding="utf-8-sig").splitlines():
        entry = line.lstrip()
        if entry.startswith("export "):
            entry = entry[len("export "):]
        variable, separator, raw_value = entry.partition("=")
        if separator and variable.strip() == name:
            return raw_value
    return None


def get_api_key_diagnostics():
    api_key, name, source = _find_api_key()
    if not api_key:
        return {"configured": False}

    raw_value = _raw_dotenv_value(name) if source == ".env" else None
    trimmed_raw = raw_value.strip() if raw_value is not None else ""
    wrapped_in_quotes = (
        len(trimmed_raw) >= 2
        and trimmed_raw[0] in ("'", '"')
        and trimmed_raw[-1] == trimmed_raw[0]
    )
    return {
        "configured": True,
        "source": source,
        "variable": name,
        "length": len(api_key),
        "surrounding_whitespace": (
            raw_value != raw_value.strip()
            if raw_value is not None
            else api_key != api_key.strip()
        ),
        "quoted_in_dotenv": wrapped_in_quotes,
        "internal_whitespace": any(char.isspace() for char in api_key),
        "literal_quote_characters": any(char in api_key for char in ("'", '"')),
        "classic_key_format": bool(
            re.fullmatch(r"AIza[0-9A-Za-z_-]{35}", api_key)
        ),
        "stale_process_value_ignored": bool(
            source == ".env"
            and any(
                os.environ.get(key_name)
                and os.environ[key_name] != api_key
                for key_name in _API_KEY_NAMES
            )
        ),
    }


def redact_api_key(error):
    message = str(error)
    for values in (_DOTENV_VALUES, os.environ):
        for name in _API_KEY_NAMES:
            value = values.get(name)
            if value:
                secret = str(value).strip()
                if secret:
                    message = message.replace(secret, "[REDACTED]")
    return message
