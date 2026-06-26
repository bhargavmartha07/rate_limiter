from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Global application configuration.

    This class loads all environment variables from the
    .env file and makes them available throughout the
    application.
    """

    # ==========================================================
    # APPLICATION
    # ==========================================================

    app_name: str = Field(alias="APP_NAME")
    app_version: str = Field(alias="APP_VERSION")
    environment: str = Field(alias="ENVIRONMENT")
    debug: bool = Field(alias="DEBUG")

    host: str = Field(alias="HOST")
    port: int = Field(alias="PORT")

    # ==========================================================
    # DATABASE
    # ==========================================================

    database_url: str = Field(alias="DATABASE_URL")

    # ==========================================================
    # REDIS
    # ==========================================================

    redis_url: str = Field(alias="REDIS_URL")

    # ==========================================================
    # DEFAULT RATE LIMIT
    # ==========================================================

    default_rate_limit_max_requests: int = Field(
        alias="DEFAULT_RATE_LIMIT_MAX_REQUESTS"
    )

    default_rate_limit_window_seconds: int = Field(
        alias="DEFAULT_RATE_LIMIT_WINDOW_SECONDS"
    )

    # ==========================================================
    # CACHE
    # ==========================================================

    client_config_cache_ttl: int = Field(
        alias="CLIENT_CONFIG_CACHE_TTL"
    )

    bucket_state_ttl: int = Field(
        alias="BUCKET_STATE_TTL"
    )

    # ==========================================================
    # SECURITY
    # ==========================================================

    bcrypt_rounds: int = Field(alias="BCRYPT_ROUNDS")
    secret_key: str = Field(alias="SECRET_KEY")

    # ==========================================================
    # LOGGING
    # ==========================================================

    log_level: str = Field(alias="LOG_LEVEL")

    # ==========================================================
    # API
    # ==========================================================

    api_prefix: str = Field(alias="API_PREFIX")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.

    The .env file is read only once during the application's
    lifetime.
    """
    return Settings()


settings = get_settings()