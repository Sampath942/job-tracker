from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    postgresql_connection_string: str

    # Required, so that the app refuses to start rather than run unprotected.
    api_key: SecretStr = Field(min_length=32)

    # Websites whose browser code may call the API, separated by commas.
    # NoDecode stops pydantic-settings from expecting a JSON list.
    cors_allowed_origins: Annotated[list[str], NoDecode] = []

    # Serves /docs, /redoc and /openapi.json. Off unless asked for, so a
    # deployment does not publish them by accident.
    enable_docs: bool = False

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # Validation errors end up in the host's logs and would otherwise
        # include the API key and the database password.
        hide_input_in_errors=True,
    )

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def split_origins(cls, v: Any) -> Any:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("cors_allowed_origins")
    @classmethod
    def validate_origins(cls, v: list[str]) -> list[str]:
        for origin in v:
            # Browsers send "https://example.com" with no path or trailing
            # slash, so anything else would silently never match.
            scheme, separator, host = origin.partition("://")
            if (
                scheme not in ("http", "https")
                or not separator
                or not host
                or "/" in host
                or "*" in host
            ):
                raise ValueError(
                    "Each origin must look like https://example.com, "
                    "with no path, trailing slash or wildcard"
                )
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
