"""Create the first administrator explicitly after applying Alembic migrations.

Run from the backend directory:
    python scripts/bootstrap_admin.py
"""
import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User, UserRole


async def main() -> None:
    if not settings.initial_admin_email or not settings.initial_admin_password:
        raise SystemExit("Definí INITIAL_ADMIN_EMAIL e INITIAL_ADMIN_PASSWORD en el entorno.")
    email = settings.initial_admin_email.strip().lower()
    async with SessionLocal() as session:
        existing = await session.scalar(select(User).where(User.email == email))
        if existing is not None:
            print(f"El usuario administrador {email} ya existe; no se modificó.")
            return
        session.add(
            User(
                email=email,
                full_name="Administrador",
                password_hash=hash_password(settings.initial_admin_password),
                role=UserRole.ADMIN,
            )
        )
        await session.commit()
    print(f"Administrador {email} creado correctamente.")


if __name__ == "__main__":
    asyncio.run(main())
