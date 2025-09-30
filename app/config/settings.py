"""Application settings loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings.sources import EnvSettingsSource


class AppBaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", extra="ignore", env_ignore_empty=True)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings=None,
        secrets_settings=None,
        file_secret_settings=None,
        **kwargs,
    ):
        class PlainEnvSource(EnvSettingsSource):
            def decode_complex_value(self, field_name, field, value):
                return value

        sources = [init_settings, PlainEnvSource(settings_cls)]
        if dotenv_settings is not None:
            sources.append(dotenv_settings)
        if secrets_settings is not None:
            sources.append(secrets_settings)
        if file_secret_settings is not None:
            sources.append(file_secret_settings)
        return tuple(sources)


class AzureOpenAISettings(AppBaseSettings):

    endpoint: str = Field(..., alias="AZURE_OPENAI_ENDPOINT")
    api_key: str = Field(..., alias="AZURE_OPENAI_API_KEY")
    api_version: str = Field(..., alias="AZURE_OPENAI_API_VERSION")
    chat_deployment: str = Field(..., alias="AZURE_OPENAI_CHAT_DEPLOYMENT")
    embed_deployment: str = Field(..., alias="AZURE_OPENAI_EMBED_DEPLOYMENT")
    request_timeout_seconds: int = Field(30, alias="AZURE_OPENAI_TIMEOUT" )
    max_retries: int = Field(5, alias="AZURE_OPENAI_MAX_RETRIES")


class DatabaseSettings(AppBaseSettings):

    dsn: str = Field(..., alias="DATABASE_URL")
    echo: bool = Field(False, alias="DATABASE_ECHO")


class StorageSettings(AppBaseSettings):

    local_storage_path: str = Field("./storage", alias="STORAGE_PATH")


class SecuritySettings(AppBaseSettings):

    api_keys: list[str] = Field(default_factory=list, alias="API_KEYS")
    cors_origins: list[str] = Field(default_factory=lambda: ["*"], alias="CORS_ORIGINS")

    @field_validator("api_keys", mode="before")
    @classmethod
    def split_api_keys(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


class ChunkingSettings(AppBaseSettings):

    chunk_size: int = Field(768, alias="RAG_CHUNK_SIZE")
    chunk_overlap: int = Field(128, alias="RAG_CHUNK_OVERLAP")
    default_top_k: int = Field(8, alias="RAG_DEFAULT_TOP_K")


class AppSettings(AppBaseSettings):

    environment: Literal["local", "dev", "staging", "prod"] = Field("local", alias="APP_ENV")
    azure_openai: AzureOpenAISettings = AzureOpenAISettings()
    database: DatabaseSettings = DatabaseSettings()
    storage: StorageSettings = StorageSettings()
    security: SecuritySettings = SecuritySettings()
    chunking: ChunkingSettings = ChunkingSettings()
    enable_telemetry: bool = Field(True, alias="ENABLE_TELEMETRY")
    locale: str = Field("en", alias="APP_LOCALE")


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return singleton settings instance."""
    return AppSettings()
