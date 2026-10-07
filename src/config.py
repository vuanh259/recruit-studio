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
    openai_embedding_base_url: str = ""
    openai_use_responses_api: bool = False
    openai_reasoning_effort: str = ""
    google_api_key: str = ""
    model_name: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_provider: Literal["", "openai", "google"] = ""

    @property
    def active_embedding_provider(self) -> str:
        return self.embedding_provider or self.ai_provider
    llm_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    llm_thinking_level: Literal["minimal", "low", "medium", "high"] = "low"
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=1, le=10)
    rag_agent_enabled: bool = False

    # Shared across workers on one host; mount data/ persistently in deployment.
    security_state_path: str = "./data/security-controls.sqlite3"
    api_requests_per_minute: int = Field(default=180, ge=1)
    api_max_concurrent: int = Field(default=16, ge=1, le=128)
    api_body_max_bytes: int = Field(default=12 * 1024 * 1024, ge=1024)
    api_body_timeout_seconds: float = Field(default=30, gt=0)
    ai_max_concurrent: int = Field(default=6, ge=1, le=64)
    ai_calls_per_request: int = Field(default=60, ge=1)
    ai_calls_per_hour: int = Field(default=300, ge=1)
    ai_global_calls_per_hour: int = Field(default=1500, ge=1)
    ai_chars_per_hour: int = Field(default=3_000_000, ge=1)
    ai_input_max_chars: int = Field(default=120_000, ge=1000)
    llm_max_output_tokens: int = Field(default=4096, ge=256, le=32768)
    ai_redact_contacts: bool = True
    ai_tracing_enabled: bool = False
    parser_isolation_enabled: bool = True
    parser_timeout_seconds: float = Field(default=20, gt=0, le=120)
    parser_memory_mb: int = Field(default=512, ge=128, le=4096)
    parser_cpu_seconds: int = Field(default=15, ge=1, le=120)
    parser_max_concurrent: int = Field(default=2, ge=1, le=8)
    malware_scan_enabled: bool = False
    malware_scanner_command: str = "clamscan"
    @property
    def active_model_name(self) -> str:
        return self.model_name

    @property
    def active_embedding_model(self) -> str:
        if self.active_embedding_provider == "google":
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
