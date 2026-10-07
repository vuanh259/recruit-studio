from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "AI20K Agent"
    app_env: Literal["development", "production", "test"] = "development"
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_host: str = "0.0.0.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    cors_origins: str = "http://localhost:3000"

    # AI providers. Production always uses a real provider; there is no demo mode.
    ai_mode: Literal["live"] = "live"
    ai_provider: Literal["openai", "google"] = "openai"
    openai_api_key: str = ""
    openai_base_url: str = ""
    google_api_key: str = ""
    model_name: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    llm_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    llm_thinking_level: Literal["minimal", "low", "medium", "high"] = "low"
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=1, le=10)
    rag_agent_enabled: bool = False
    @property
    def active_model_name(self) -> str:
        if self.ai_provider == "google":
            if (
                not self.model_name
                or self.model_name in ("gemini-2.5-flash", "gemini-2.5-flash-lite", "gpt-4o-mini")
                or self.model_name.startswith("gemini-2.")
                or self.model_name.startswith("gemini-1.")
            ):
                return "gemini-3.5-flash-lite"
        return self.model_name

    @property
    def active_embedding_model(self) -> str:
        if self.ai_provider == "google":
            if not self.embedding_model or self.embedding_model == "text-embedding-3-small":
                return "models/gemini-embedding-001"
        return self.embedding_model

    # Database
    database_url: str = ""

    # Vector Store
    chroma_persist_dir: str = "./data/chroma"


@lru_cache
def get_settings() -> Settings:
    return Settings()
