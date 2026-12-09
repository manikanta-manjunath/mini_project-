"""Application settings and environment configuration."""

from pathlib import Path
from typing import Dict, List, Optional, Union
from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment or .env file."""

    app_name: str = "Battery Recovery Lab API"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False

    # Server configuration
    host: str = "0.0.0.0"
    port: int = 8000
    api_prefix: str = "/api/v1"

    # Database configuration (SQLite for local dev, PostgreSQL for cloud)
    database_url: str = f"sqlite:///{BASE_DIR / 'battery_recovery.db'}"
    auto_migrate: bool = True

    # Artifacts and Model Manifests
    models_dir: str = str(BASE_DIR / "backend" / "models")
    manifests_dir: str = str(BASE_DIR / "backend" / "models" / "manifests")
    manifest_path: str = str(BASE_DIR / "backend" / "models" / "manifests" / "models.json")
    artifacts_dir: str = str(BASE_DIR / "backend" / "models" / "artifacts")

    # Static site path (if hosting the frontend prototype)
    static_site_dir: str = str(
        BASE_DIR / "documentation" / "05-deployment" / "web-integration" / "site"
    )

    # CORS and API access
    allowed_origins: List[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias=AliasChoices("ALLOWED_ORIGINS", "CORS_ORIGINS"),
    )
    cors_allow_credentials: bool = True
    cors_allow_methods: List[str] = ["*"]
    cors_allow_headers: List[str] = ["*"]
    api_key: Optional[str] = None

    # Per-process request controls
    rate_limit_requests: int = Field(120, gt=0)
    batch_rate_limit_requests: int = Field(10, gt=0)
    export_rate_limit_requests: int = Field(5, gt=0)
    rate_limit_window_seconds: int = Field(60, gt=0)
    max_request_body_bytes: int = Field(1_048_576, gt=0)

    # Default model versions per metal target
    default_models: Dict[str, str] = {
        "Li": "krr-li-v1",
        "Co": "krr-co-v1",
        "Ni": "krr-ni-v1",
        "Mn": "krr-mn-v1",
    }

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / "backend" / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgresql_driver(cls, value: str) -> str:
        for prefix in ("postgres://", "postgresql://", "postgresql+psycopg2://"):
            if value.startswith(prefix):
                return f"postgresql+psycopg://{value[len(prefix):]}"
        return value

    @field_validator("api_key", mode="before")
    @classmethod
    def normalize_api_key(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = str(value).strip()
        return normalized or None

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def normalize_allowed_origins(cls, value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, str):
            value = [value]
        return [origin.strip() for origin in value]

    @model_validator(mode="after")
    def validate_production_origins(self) -> "Settings":
        if self.environment.strip().lower() == "production" and "*" in self.allowed_origins:
            raise ValueError("Production ALLOWED_ORIGINS must not contain a wildcard.")
        return self


settings = Settings()
