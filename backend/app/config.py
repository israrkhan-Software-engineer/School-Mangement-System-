from functools import lru_cache

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    database_url: str
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    cors_origins: list[str] = ["http://localhost:3000"]
    password_reset_minutes: int = 30
    password_reset_url: str = "http://localhost:3000/reset-password"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_sender: str = "noreply@example.com"
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    redis_url: str = "redis://localhost:6379/0"
    rate_limit_backend: str = "memory"
    storage_backend: str = "local"
    local_storage_root: str = "./storage"
    s3_bucket: str | None = None
    s3_region: str | None = None
    s3_endpoint_url: str | None = None
    s3_access_key: str | None = None
    s3_secret_key: SecretStr | None = None
    push_provider: str = "disabled"
    push_api_key: SecretStr | None = None
    mfa_encryption_key: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_prefix="SMS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_security_settings(self):
        if self.app_env not in {"development", "test", "production"}:
            raise ValueError("SMS_APP_ENV must be development, test, or production")
        if self.app_env == "production":
            if len(self.jwt_secret.get_secret_value()) < 32:
                raise ValueError("Production SMS_JWT_SECRET must be at least 32 characters")
            if any(origin == "*" for origin in self.cors_origins):
                raise ValueError("Wildcard CORS origins are not allowed in production")
            if self.smtp_use_ssl and self.smtp_use_tls:
                raise ValueError("Configure SMTP SSL or STARTTLS, not both")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

