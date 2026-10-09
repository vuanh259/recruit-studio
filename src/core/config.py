from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "T-104 AI Recruitment Screening"
    GOOGLE_CLIENT_ID: str = ""
    DATABASE_URL: str = ""
    DATABASE_POOL_MAX_CONNECTIONS: int = Field(default=8, ge=1, le=64)
    DATABASE_SCHEMA: str = Field(default="recruit_studio", pattern=r"^[a-z][a-z0-9_]{0,62}$")

    @field_validator("DATABASE_SCHEMA")
    @classmethod
    def application_schema(cls, value):
        if value.startswith("pg_") or value == "information_schema":
            raise ValueError("DATABASE_SCHEMA must be an application schema")
        return value
    GDRIVE_KEY_PATH: str = "service_account.json"
    GDRIVE_FOLDER_ID: str = ""
    GOOGLE_CLIENT_ID: str = ""
    STORAGE_PROVIDER: Literal["auto", "gdrive", "supabase"] = "auto"
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_BUCKET: str = ""


settings = Settings()
