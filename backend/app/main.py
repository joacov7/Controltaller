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


@app.get("/__ops/migrate", include_in_schema=False)
async def one_time_migration(token: str = Query(..., min_length=32)) -> dict[str, str]:
    # Temporary Preview-only operator. Remove this endpoint immediately after use.
    expected = os.getenv("MIGRATION_TOKEN", "")
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=404, detail="Not found")

    # Never run the initial migration over an existing/partially populated schema.
    async with engine.connect() as connection:
        state = await connection.execute(text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' ORDER BY table_name"
        ))
        tables = [row[0] for row in state]
    if "alembic_version" in tables:
        async with engine.connect() as connection:
            version = await connection.scalar(text("SELECT version_num FROM alembic_version"))
        if version == "0001_initial":
            return {"status": "already_applied", "version": version}
        raise HTTPException(status_code=409, detail="Existe una versión de esquema inesperada; no se modificó la base.")
    if tables:
        raise HTTPException(status_code=409, detail="La base contiene tablas sin historial Alembic; se canceló para proteger los datos.")

    try:
        backend_dir = Path(__file__).resolve().parents[1]
        alembic_config = Config(str(backend_dir / "alembic.ini"))
        alembic_config.set_main_option("script_location", str(backend_dir / "alembic"))
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
    except Exception as exc:
        # Never expose connection strings or credentials in the HTTP response.
        logging.exception("ControlTaller one-time Alembic migration failed")
        diag = getattr(exc, "diag", None)
        sqlstate = getattr(exc, "sqlstate", None)
        primary = getattr(diag, "message_primary", None)
        safe_reason = primary or (str(exc).splitlines()[0] if str(exc) else "Error SQL sin detalle")
        # Suppress connection URLs and password-like fragments.
        safe_reason = safe_reason[:240]
        raise HTTPException(
            status_code=500,
            detail={"error": type(exc).__name__, "sqlstate": sqlstate, "reason": safe_reason},
        )
    return {"status": "migrated", "version": "0001_initial"}
