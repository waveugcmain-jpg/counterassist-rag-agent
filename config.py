"""Central configuration. Everything is overridable from .env / environment variables."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent

# Airport runs on IST. Cloud servers default to UTC, so pin the process clock (Linux/macOS only).
os.environ.setdefault("TZ", "Asia/Kolkata")
try:
    import time as _time
    _time.tzset()
except AttributeError:  # Windows: local clock is already the machine's zone
    pass
load_dotenv(ROOT / ".env")

# Streamlit Cloud: copy secrets into env, stripping stray whitespace/quotes from pasting.
try:
    import streamlit as _st
    for _k, _v in dict(_st.secrets).items():
        if isinstance(_v, str):
            os.environ[_k] = _v.strip().strip('"').strip("'").strip()
except Exception:
    pass


def key_diagnostic() -> str:
    """Non-secret summary of the configured key (prefix + length) for debugging auth errors."""
    k = os.getenv("ANTHROPIC_API_KEY", "")
    return f"key prefix={k[:10]!r} length={len(k)} (expected length ~106-108)"


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


LLM_PROVIDER = _env("LLM_PROVIDER", "anthropic")
LLM_MODEL = _env("LLM_MODEL", "claude-haiku-5-5")
LLM_MAX_TOKENS = int(_env("LLM_MAX_TOKENS", "2048"))

EMBED_MODEL = _env("EMBED_MODEL", "BAAI/bge-small-en-v1.5")

TOP_K = int(_env("TOP_K", "5"))
SIMILARITY_THRESHOLD = float(_env("SIMILARITY_THRESHOLD", "0.57"))

CHUNK_TOKENS = int(_env("CHUNK_TOKENS", "650"))
CHUNK_OVERLAP = int(_env("CHUNK_OVERLAP", "100"))

KB_DIR = ROOT / _env("KB_DIR", "kb")
CHROMA_DIR = ROOT / _env("CHROMA_DIR", "chroma_db")
COLLECTION_NAME = _env("COLLECTION_NAME", "airline_kb")
TICKET_LOG = ROOT / _env("TICKET_LOG", "tickets/tickets.jsonl")

MEMORY_TURNS = 5  # last 5 user/assistant exchanges, in-session only

AIRLINE_NAME = "SkyBharat Airways"  # fictional airline used throughout the synthetic KB
