from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, SecretStr, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from stovie.bootstrap import defaults

_REPO_ROOT = Path(__file__).resolve().parents[4]


def _csv(value: object) -> object:
    if isinstance(value, str):
        return [p.strip() for p in value.split(",") if p.strip()]
    return value


class AiSettings(BaseSettings):
    """Own class: only here does `__` nest (PROVIDER_API_KEY__GOOGLE -> provider_api_key["google"])."""

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore", env_nested_delimiter="__")

    model_specification: Annotated[list[str], NoDecode] = Field(default_factory=list)
    decision_model_specification: Annotated[list[str], NoDecode] = Field(default_factory=list)
    provider_api_key: dict[str, SecretStr] = Field(default_factory=dict)
    provider_base_url: dict[str, str] = Field(default_factory=dict)
    # Overrides the capability table per entry: {"ollama/my-model": ["vision"]}
    model_capabilities: dict[str, list[str]] = Field(default_factory=dict)
    logfire_token: SecretStr | None = None

    @field_validator("model_specification", "decision_model_specification", mode="before")
    @classmethod
    def _parse(cls, v: object, info: ValidationInfo) -> object:
        if not isinstance(v, str):
            return v
        try:
            return json.loads(v) if v.strip() else []
        except json.JSONDecodeError:
            name = str(info.field_name).upper()
            raise ValueError(f'{name} must be a JSON list, e.g. ["openai/<model>"]') from None

    @field_validator("provider_api_key", "provider_base_url", mode="before")
    @classmethod
    def _lower(cls, v: object) -> object:
        return {k.lower(): x for k, x in v.items()} if isinstance(v, dict) else v


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore", populate_by_name=True)

    app_secret_key: SecretStr = Field(validation_alias="APP_SECRET_KEY")
    app_base_url: str = Field("http://localhost:8000", validation_alias="APP_BASE_URL")
    app_env: Literal["dev", "prod"] = Field("prod", validation_alias="APP_ENV")
    trusted_proxies: Annotated[list[str], NoDecode] = Field(
        default_factory=list, validation_alias="TRUSTED_PROXIES"
    )
    modules_disabled: Annotated[list[str], NoDecode] = Field(
        default_factory=list, validation_alias=AliasChoices("STOVIE_MODULES__DISABLED")
    )
    importing_allowed_internal_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=list, validation_alias="STOVIE_IMPORTING__ALLOWED_INTERNAL_HOSTS"
    )
    ai: AiSettings = Field(default_factory=AiSettings)
    data_dir: Path = Field(Path(defaults.DATA_DIR), validation_alias="APP_DATA_DIR")
    frontend_dir: Path | None = Field(_REPO_ROOT / "frontend" / "build", validation_alias="APP_FRONTEND_DIR")
    host: str = Field("127.0.0.1", validation_alias="APP_HOST")  # the container image sets 0.0.0.0
    port: int = Field(defaults.API_PORT, validation_alias="APP_PORT")

    @field_validator("trusted_proxies", "modules_disabled", "importing_allowed_internal_hosts", mode="before")
    @classmethod
    def _split(cls, v: object) -> object:
        return _csv(v)

    @field_validator("app_secret_key")
    @classmethod
    def _secret_length(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value()) < 32:
            raise ValueError("APP_SECRET_KEY must be at least 32 characters (openssl rand -hex 32)")
        return v

    @property
    def db_path(self) -> Path:
        return self.data_dir / defaults.DB_FILENAME

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"
