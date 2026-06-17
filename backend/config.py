"""
Application configuration via Pydantic Settings.
Loads from .env file automatically.
"""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env path relative to this file so it works regardless of CWD.
# Searches:  backend/.env  →  project-root/.env  (whichever exists first)
_THIS_DIR = Path(__file__).parent          # backend/
_ROOT_DIR = _THIS_DIR.parent               # RAG project/

def _find_env() -> str:
    for candidate in [_THIS_DIR / ".env", _ROOT_DIR / ".env"]:
        if candidate.exists():
            return str(candidate)
    return str(_ROOT_DIR / ".env")         # fallback (will silently miss)

_ENV_FILE = _find_env()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Gemini ───────────────────────────────────────────────
    gemini_api_key: str = ""
    embedding_model: str = "models/gemini-embedding-001"
    embedding_dimension: int = 768
    embedding_batch_size: int = 10
    llm_model: str = "models/gemini-2.5-flash"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 8192

    # ── Cohere ───────────────────────────────────────────────
    cohere_api_key: str = ""

    # ── Pinecone ─────────────────────────────────────────────
    pinecone_api_key: str = ""
    pinecone_index_name: str = "rag-project"
    pinecone_namespace: str = "default"

    # ── Upload ───────────────────────────────────────────────
    upload_dir: str = "uploads"
    max_file_size_mb: int = 50
    allowed_extensions: str = "pdf,docx"

    # ── Retrieval ────────────────────────────────────────────
    retrieval_top_k: int = 10
    retrieval_fetch_k: int = 30
    retrieval_lambda: float = 0.5

    # ── Multi-Query + Hybrid Pipeline ────────────────────────
    multiquery_count: int = 3           # sub-queries generated per user question
    retrieval_vector_top_k: int = 10    # vector search results per sub-query
    retrieval_keyword_top_k: int = 10   # keyword (BM25) search results per sub-query
    rrf_k: int = 60                     # RRF smoothing constant (standard = 60)
    rerank_top_n: int = 5              # final docs returned after Cohere rerank

    # ── Chunking ─────────────────────────────────────────────
    chunk_max_characters: int = 4000
    chunk_overlap: int = 200
    new_after_n_chars: int = 3800

    # ── Server ───────────────────────────────────────────────
    frontend_url: str = "http://localhost:5173"
    log_level: str = "INFO"

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_extensions.split(",")]

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    return Settings()
