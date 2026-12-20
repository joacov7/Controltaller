from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models.catalog import Customer
from app.models.user import User, UserRole
from app.schemas.catalog import CustomerCreate, CustomerRead

router = APIRouter(prefix="/customers", tags=["customers"])


def serialize_customer(customer: Customer, user: User) -> dict:
    return {
        "id": customer.id, "user_id": user.id, "email": user.email,
        "full_name": user.full_name, "business_name": customer.business_name,
        "phone": customer.phone, "tax_id": customer.tax_id, "is_active": user.is_active,
    }


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
async def create_customer(
    data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR)),
):
    email = data.email.strip().lower()
    existing = await db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="Ya existe un usuario con ese email")
    user = User(
        email=email, full_name=data.full_name.strip(),
        password_hash=hash_password(data.password), role=UserRole.CUSTOMER,
    )
    db.add(user)
    await db.flush()
    customer = Customer(
        user_id=user.id, business_name=data.business_name,
        phone=data.phone, tax_id=data.tax_id,
    )
    db.add(customer)
    await db.commit()
    await db.refresh(customer)
    await db.refresh(user)
    return serialize_customer(customer, user)


@router.get("", response_model=list[CustomerRead])
async def list_customers(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR)),
):
    customers = (await db.execute(select(Customer).order_by(Customer.id.desc()))).scalars().all()
    result = []
    for customer in customers:
        user = await db.get(User, customer.user_id)
        if user:
            result.append(serialize_customer(customer, user))
    return result


@router.get("/me", response_model=CustomerRead)
async def my_customer_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="Esta ruta es exclusiva para clientes")
    customer = await db.scalar(select(Customer).where(Customer.user_id == user.id))
    if customer is None:
        raise HTTPException(status_code=404, detail="Perfil de cliente no encontrado")
    return serialize_customer(customer, user)
