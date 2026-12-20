from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ControlTaller API"
    environment: str = "development"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = "postgresql+asyncpg://controltaller:controltaller@localhost:5432/controltaller"
    jwt_secret: str = "CHANGE-ME-IN-ENVIRONMENT"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    initial_admin_email: str | None = None
    initial_admin_password: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
