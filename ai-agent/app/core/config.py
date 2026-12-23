from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AI_AGENT_", env_file=".env", extra="ignore")

    environment: Literal["development", "production"] = "development"
    service_token: SecretStr = Field(min_length=32)
    log_level: str = "INFO"

    # The only backend this service will download from or report to.
    backend_url: str = "http://localhost:8000"

    # AI provider. Without a key and model, evaluation requests are refused; nothing is invented.
    provider: Literal["anthropic", "openai_compatible"] = "anthropic"
    provider_base_url: str = ""
    api_key: SecretStr = SecretStr("")
    model: str = ""
    max_output_tokens: int = 8000
    input_price_per_mtok: float = 0.0
    output_price_per_mtok: float = 0.0

    github_api_url: str = "https://api.github.com"
    github_token: SecretStr = SecretStr("")

    max_jobs_per_hour: int = 120
    workers: int = 2

    @property
    def provider_ready(self) -> bool:
        return bool(self.api_key.get_secret_value() and self.model)


@lru_cache
def get_settings() -> Settings:
    return Settings()
