import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App Config
    APP_NAME: str = "PROJECT_HIVE"
    ENV: str = "development"
    LOG_LEVEL: str = "INFO"  # <-- Eksik olan buydu, eklendi.

    # API Keys
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None

    # URLs
    OLLAMA_BASE_URL: str = "http://localhost:11434/api"

    # Models
    DEFAULT_CLOUD_MODEL: str = "gemini-1.5-pro"
    DEFAULT_LOCAL_MODEL: str = "qwen2.5-coder:7b"

    # System Settings (Env dosyasındakilerle eşleşmeli)
    MAX_SWARM_ROUNDS: int = 3
    ENABLE_SELF_HEALING: bool = True

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()