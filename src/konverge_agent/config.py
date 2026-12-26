"""Application settings, loaded from environment variables / ``.env``."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """All tunables in one place. Env vars are prefixed with ``KONVERGE_``."""

    model_config = SettingsConfigDict(
        env_prefix="KONVERGE_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        validate_by_name=True,
    )

    # LLM (OpenAI open-weight model served by Amazon Bedrock)
    aws_region: str = Field(default="us-west-2", validation_alias="AWS_REGION")
    bedrock_model_id: str = "openai.gpt-oss-120b-1:0"
    llm_temperature: float = Field(default=0.0, ge=0.0, le=1.0)
    llm_max_tokens: int = Field(default=1024, gt=0)

    # Agent / guardrails
    max_agent_steps: int = Field(default=5, ge=1, le=20)
    max_input_chars: int = Field(default=1000, ge=10)

    # Paths
    data_path: Path = PROJECT_ROOT / "data" / "entities.csv"
    skills_dir: Path = PROJECT_ROOT / "skills"
    metrics_log_path: Path | None = PROJECT_ROOT / "logs" / "interactions.jsonl"
    metrics_buffer_size: int = Field(default=500, ge=1)
    # Emit every interaction as a structured log line (CloudWatch when on Lambda).
    log_interactions: bool = False

    # Security: when set, /v1/* endpoints require this value in the X-API-Key header.
    api_key: SecretStr | None = None

    # Dashboard
    api_base_url: str = "http://localhost:8000"

    @field_validator("metrics_log_path", "api_key", mode="before")
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        """Let an empty env var disable an optional setting."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    def resolve(self, path: Path) -> Path:
        """Interpret relative paths against the project root."""
        return path if path.is_absolute() else PROJECT_ROOT / path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
