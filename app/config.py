"""The only module that reads environment variables (Constitution V)."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNBOOK_DIR = ROOT / "data" / "runbooks"
TCODES_PATH = ROOT / "data" / "tcodes.json"
INDEX_DIR = ROOT / "data" / "index"
CACHE_DIR = ROOT / "data" / "cache"
CHAT_CACHE_DIR = ROOT / "data" / "chat_cache"
USAGE_PATH = ROOT / "data" / "usage.json"


class ConfigError(Exception):
    """Required configuration is missing or malformed."""


def _str(name: str, default: str | None = None) -> str:
    value = os.environ.get(name) or default
    if not value:
        raise ConfigError(f"{name} is not set. Copy .env.example to .env and fill it in.")
    return value


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


def _float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc


def _choice(name: str, default: str, allowed: tuple[str, ...]) -> str:
    value = _str(name, default)
    if value not in allowed:
        raise ConfigError(f"{name} must be one of {allowed}, got {value!r}")
    return value


# Only read when embeddings are actually needed, so bm25 mode works with no key at all.
def base_url() -> str:
    return _str("OPENAI_BASE_URL", "https://llm.nat-d.uk/v1")


def api_key() -> str:
    return _str("OPENAI_API_KEY")


# Chat and embeddings may live behind different gateways (the course proxy serves bge-m3
# but its chat model is unreliable). Each falls back to OPENAI_* when unset, so an
# existing single-gateway .env keeps working unchanged.
def chat_base_url() -> str:
    return os.environ.get("CHAT_BASE_URL") or base_url()


def chat_api_key() -> str:
    return os.environ.get("CHAT_API_KEY") or api_key()


def embed_base_url() -> str:
    return os.environ.get("EMBED_BASE_URL") or base_url()


def embed_api_key() -> str:
    return os.environ.get("EMBED_API_KEY") or api_key()


def embed_model() -> str:
    return _str("EMBED_MODEL", "bge-m3")


def chat_model() -> str:
    return _str("CHAT_MODEL", "gemma-4-E4B-it")


def daily_chat_limit() -> int:
    return _int("DAILY_CHAT_LIMIT", 200)


def daily_embed_limit() -> int:
    return _int("DAILY_EMBED_LIMIT", 500)


def max_steps() -> int:
    return _int("MAX_STEPS", 5)


def retrieval_mode() -> str:
    return _choice("RETRIEVAL_MODE", "hybrid", ("dense", "bm25", "hybrid"))


def chunk_strategy() -> str:
    return _choice("CHUNK_STRATEGY", "section", ("fixed", "section"))


def top_k() -> int:
    return _int("TOP_K", 3)


def min_score() -> float:
    return _float("MIN_SCORE", 0.40)


def allowed_origins() -> list[str]:
    """CORS origins the API accepts requests from (comma-separated). Only needed when the
    web frontend is deployed on a different origin than the API — same-origin dev via the
    Next.js rewrite needs no CORS at all."""
    return [origin.strip() for origin in _str("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
