"""Application configuration, loaded from environment / .env file."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # .../backend
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LM Studio
    lmstudio_url: str = "http://localhost:1234/v1"
    lmstudio_api_key: str = "lm-studio"
    chat_model: str = "local-model"
    embed_model: str = "nomic-embed-text"

    # Retrieval / chunking (sizes are measured in words)
    chunk_size: int = 120
    chunk_overlap: int = 20
    top_k: int = 4  # final number of chunks used as context

    # Reranking: over-fetch retrieve_k candidates, then a cross-encoder
    # re-scores them and keeps the best top_k. Falls back gracefully if the
    # reranker model/dependency is unavailable.
    retrieve_k: int = 12
    rerank_enabled: bool = True
    rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Network
    request_timeout: float = 60.0
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
