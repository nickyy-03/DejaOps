from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)
    cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")

    # Hindsight
    hindsight_base_url: str = Field(default="https://api.hindsight.ai")
    hindsight_api_key: str = Field(default="")
    hindsight_bank_id: str = Field(default="northwind-sre")
    hindsight_timeout_seconds: float = Field(default=30.0)

    # Groq
    groq_api_key: str = Field(default="")
    groq_primary_model: str = Field(default="openai/gpt-oss-120b")
    groq_fallback_model: str = Field(default="qwen/qwen3-32b")
    groq_max_retries: int = Field(default=3)
    groq_timeout_seconds: float = Field(default=45.0)

    # Data
    data_dir: Path = Field(default=ROOT_DIR / "data")

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
