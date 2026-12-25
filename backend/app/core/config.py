from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ControlTaller API"
    environment: str = "development"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = Field(
        default="postgresql+psycopg://controltaller:controltaller@localhost:5432/controltaller",
        validation_alias=AliasChoices("DATABASE_URL", "POSTGRES_URL"),
    )
    database_url_unpooled: str | None = Field(
        default=None,
        validation_alias=AliasChoices("DATABASE_URL_UNPOOLED", "POSTGRES_URL_NON_POOLING"),
    )
    jwt_secret: str = "CHANGE-ME-IN-ENVIRONMENT"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    initial_admin_email: str | None = None
    initial_admin_password: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    @staticmethod
    def normalize_async_url(value: str) -> str:
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    @property
    def async_database_url(self) -> str:
        return self.normalize_async_url(self.database_url)

    @property
    def migration_database_url(self) -> str:
        # Alembic uses a synchronous SQLAlchemy engine. Explicitly select
        # psycopg 3; the bare postgresql:// URL defaults to psycopg2.
        url = (self.database_url_unpooled or self.database_url).strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        if url.startswith("postgresql+asyncpg://"):
            return "postgresql+psycopg://" + url[len("postgresql+asyncpg://"):]
        if url.startswith("postgresql+psycopg://"):
            return url
        return url

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origin.split(",") if origin.strip()]


settings = Settings()
