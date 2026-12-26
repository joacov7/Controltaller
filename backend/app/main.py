from contextlib import asynccontextmanager
import asyncio
import hmac
import logging
import os
from pathlib import Path

from alembic import command
from alembic.config import Config

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.auth import router as auth_router
from app.api.catalog import router as catalog_router
from app.api.customers import router as customers_router
from app.api.orders import router as orders_router
from app.api.inventory import router as inventory_router
from app.api.production import router as production_router
from app.core.config import settings
from app.db.session import engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Do not run schema migrations or database writes in a serverless
    # application startup. Instances can start concurrently and cold-start
    # repeatedly. Run "alembic upgrade head" as a separate deployment step.
    yield
    await engine.dispose()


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
    # Liveness only: confirms the ASGI app can answer requests.
    return {"status": "ok", "service": "controltaller-api"}


@app.get("/ready", tags=["health"])
async def readiness() -> dict[str, str]:
    # Readiness checks the database and the minimum schema needed by auth.
    try:
        async with engine.connect() as connection:
            schema_objects = await connection.execute(
                text(
                    "SELECT to_regclass('public.users'), "
                    "to_regclass('public.alembic_version')"
                )
            )
            users_table, version_table = schema_objects.one()
            if users_table is None or version_table is None:
                migration_version = None
            else:
                migration_version = await connection.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Base de datos no disponible",
        )
    if migration_version is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Esquema pendiente: ejecutar alembic upgrade head.",
        )
    if migration_version != "0001_initial":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La versión de la base no coincide con las migraciones del backend.",
        )
    return {"status": "ready", "database": "ok", "schema": migration_version}


@app.get("/api/v1", tags=["meta"])
async def api_root() -> dict[str, str]:
    return {"name": settings.app_name, "version": "0.6.0"}
