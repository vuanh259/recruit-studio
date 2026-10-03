from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "T-104 AI Recruitment Screening"
    DATABASE_URL: str = ""
    GDRIVE_KEY_PATH: str = "service_account.json"
    GDRIVE_FOLDER_ID: str = ""
    STORAGE_PROVIDER: Literal["auto", "gdrive", "supabase"] = "auto"
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_BUCKET: str = ""
    HR_API_TOKEN: str = ""
    HR_AUTH_SUBJECT: str = "local-hr"
    GOOGLE_CLIENT_ID: str = ""


settings = Settings()
