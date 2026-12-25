import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.auth import router as auth_router
from app.api.catalog import router as catalog_router
from app.api.customers import router as customers_router
from app.api.orders import router as orders_router
from app.api.inventory import router as inventory_router
from app.api.production import router as production_router
from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal, engine
from app.models.base import Base
from app.models.user import User, UserRole
import app.models.user  # noqa: F401
import app.models.catalog  # noqa: F401
import app.models.orders  # noqa: F401
import app.models.inventory  # noqa: F401
import app.models.production  # noqa: F401

logger = logging.getLogger("controltaller.startup")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "ControlTaller startup: vercel_env=%s environment=%s",
        os.getenv("VERCEL_ENV", "unset"),
        settings.environment,
    )

    # Preview only: apply reviewed Alembic migrations before bootstrapping the
    # initial administrator. Production migrations remain an explicit operation.
    if os.getenv("VERCEL_ENV") == "preview":
        try:
            backend_dir = Path(__file__).resolve().parents[1]
            alembic_config = Config(str(backend_dir / "alembic.ini"))
            alembic_config.set_main_option("script_location", str(backend_dir / "alembic"))
            logger.info("ControlTaller startup: beginning preview Alembic upgrade")
            command.upgrade(alembic_config, "head")
            logger.info("ControlTaller startup: preview Alembic upgrade completed")
        except Exception:
            logger.exception("ControlTaller startup failed during Alembic migration")
            raise

    if settings.environment == "development":
        try:
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.create_all)
        except Exception:
            logger.exception("ControlTaller startup failed during development schema creation")
            raise

    if settings.initial_admin_email and settings.initial_admin_password:
        try:
            async with SessionLocal() as session:
                email = settings.initial_admin_email.strip().lower()
                existing = await session.scalar(select(User).where(User.email == email))
                if existing is None:
                    session.add(User(
                        email=email,
                        full_name="Administrador",
                        password_hash=hash_password(settings.initial_admin_password),
                        role=UserRole.ADMIN,
                    ))
                    await session.commit()
            logger.info("ControlTaller startup: initial admin check completed")
        except Exception:
            logger.exception("ControlTaller startup failed during initial admin bootstrap")
            raise

    logger.info("ControlTaller startup completed")
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.6.0",
    description="API para pedidos, inventario y producción de talleres.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(catalog_router, prefix="/api/v1")
app.include_router(customers_router, prefix="/api/v1")
app.include_router(orders_router, prefix="/api/v1")
app.include_router(inventory_router, prefix="/api/v1")
app.include_router(production_router, prefix="/api/v1")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "controltaller-api"}


@app.get("/api/v1", tags=["meta"])
async def api_root() -> dict[str, str]:
    return {"name": settings.app_name, "version": "0.6.0"}
