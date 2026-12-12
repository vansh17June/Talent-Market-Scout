from functools import lru_cache

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: SecretStr
    internal_api_secret: SecretStr = Field(min_length=32)
    demo_mode: bool = False
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "llama-3.3-70b-versatile"
    groq_fallback_model: str = "llama-3.1-8b-instant"
    adzuna_app_id: str = ""
    adzuna_app_key: SecretStr = SecretStr("")
    min_postings: int = Field(30, ge=1)
    target_postings: int = Field(60, ge=1, le=500)
    batch_size: int = Field(10, ge=1, le=12)
    max_parallel_batches: int = Field(3, ge=1, le=8)
    max_llm_retries: int = Field(1, ge=0, le=2)

    @model_validator(mode="after")
    def validate_configuration(self):
        if self.min_postings > self.target_postings:
            raise ValueError("MIN_POSTINGS exceeds TARGET_POSTINGS")
        if not self.demo_mode and not (
            self.groq_api_key and self.adzuna_app_id and self.adzuna_app_key
        ):
            raise ValueError("Live mode requires Groq and Adzuna credentials")
        return self


@lru_cache
def settings():
    return Settings()
