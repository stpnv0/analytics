from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ClickHouseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CLICKHOUSE_", env_file=".env", extra="ignore")
    host: str = "localhost"
    port: int = Field(default=8123, ge=1, le=65535)
    database: str = Field(default="aviation", pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    user: str = "default"
    password: str = ""


class GeneratorSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GENERATOR_", env_file=".env", extra="ignore", env_ignore_empty=True
    )
    batch_size: int = Field(default=256, ge=2, le=100000)
    backfill_start: datetime | None = None  # ISO UTC; иначе скользящее окно истории
    history_days: int = Field(default=42, ge=1)
    backfill_step_seconds: float = Field(default=180, ge=0.1)
    realtime_step_seconds: float = Field(default=0.5, ge=0.001)
    flush_seconds: float = Field(default=3, gt=0)
    seed: int = 42
    anomaly_probability: float = Field(default=0.012, ge=0, le=1)
    log_level: str = "INFO"
    retry_max_attempts: int = Field(default=5, ge=1)
    retry_base_delay_seconds: float = Field(default=0.5, ge=0)
    retry_max_delay_seconds: float = Field(default=30, ge=0)
    retry_backoff_factor: float = Field(default=2, ge=1)
    control_host: str = "0.0.0.0"
    control_port: int = Field(default=0, ge=0, le=65535)


@dataclass(frozen=True)
class Settings:
    generator: GeneratorSettings
    clickhouse: ClickHouseSettings


@lru_cache
def get_settings() -> Settings:
    return Settings(GeneratorSettings(), ClickHouseSettings())
