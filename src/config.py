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

    # LLM
    google_api_key: str = ""
    model_name: str = "gemini-3.5-flash"
    embedding_model: str = "gemini-embedding-001"
    llm_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    llm_thinking_level: Literal["minimal", "low", "medium", "high"] = "low"
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=1, le=10)
    rag_agent_enabled: bool = False
    ai_mode: Literal["live", "demo"] = "live"

    @property
    def active_model_name(self) -> str:
        return "demo-local-v1" if self.ai_mode == "demo" else self.model_name

    @property
    def active_embedding_model(self) -> str:
        return "demo-hash-v1" if self.ai_mode == "demo" else self.embedding_model

    # Database
    database_url: str = ""

    # Vector Store
    chroma_persist_dir: str = "./data/chroma"


@lru_cache
def get_settings() -> Settings:
    return Settings()
