from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LLM Inference API"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "LiquidAI/lfm2.5-2.6b:latest"
    ollama_temperature: float = 0.7
    cors_origins: list[str] = ["http://localhost:3000"]
    database_url: str = ""
    clerk_jwks_url: str = ""
    clerk_issuer: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
