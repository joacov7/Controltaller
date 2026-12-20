from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.catalog import Customer, Product, ProductVariant
from app.models.orders import Order, OrderItem, OrderStatus
from app.models.user import User, UserRole
from app.schemas.orders import OrderCreate, OrderRead, OrderStatusUpdate

router = APIRouter(tags=["orders"])
MANAGERS = (UserRole.ADMIN, UserRole.SUPERVISOR)


async def _load_order(db: AsyncSession, order_id: int) -> Order:
    order = await db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return order


@router.post("/customer/orders", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def create_customer_order(
    data: OrderCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="Solo los clientes pueden crear pedidos desde el portal")
    customer = await db.scalar(select(Customer).where(Customer.user_id == user.id))
    if customer is None:
        raise HTTPException(status_code=404, detail="No existe un perfil comercial para este usuario")

    quantities: dict[int, Decimal] = defaultdict(Decimal)
    for item in data.items:
        quantities[item.variant_id] += item.quantity

    variants = (await db.execute(
        select(ProductVariant, Product)
        .join(Product, Product.id == ProductVariant.product_id)
        .where(ProductVariant.id.in_(list(quantities)))
        .with_for_update(of=ProductVariant)
    )).all()
    variant_map = {variant.id: (variant, product) for variant, product in variants}
    if len(variant_map) != len(quantities):
        raise HTTPException(status_code=422, detail="Uno o más productos ya no están disponibles")
    for variant, product in variant_map.values():
        if not variant.is_active or not product.is_active:
            raise HTTPException(status_code=422, detail=f"La variante {variant.sku} no está disponible")

    order = Order(customer_id=customer.id, customer_note=data.customer_note, status=OrderStatus.PENDING_REVIEW)
    total = Decimal("0.00")
    for variant_id, quantity in quantities.items():
        variant, product = variant_map[variant_id]
        unit_price = variant.price
        line_total = (unit_price * quantity).quantize(Decimal("0.01"))
        total += line_total
        order.items.append(OrderItem(
            variant_id=variant.id,
            sku_snapshot=variant.sku,
            product_name_snapshot=product.name,
            variant_name_snapshot=variant.name,
            quantity=quantity,
            unit_price=unit_price,
            line_total=line_total,
        ))
    order.total = total
    db.add(order)
    await db.commit()
    return await _load_order(db, order.id)


@router.get("/customer/orders", response_model=list[OrderRead])
async def list_my_orders(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role != UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="Esta ruta es exclusiva para clientes")
    customer = await db.scalar(select(Customer).where(Customer.user_id == user.id))
    if customer is None:
        raise HTTPException(status_code=404, detail="Perfil de cliente no encontrado")
    result = await db.execute(
        select(Order).options(selectinload(Order.items))
        .where(Order.customer_id == customer.id).order_by(Order.created_at.desc())
    )
    return result.scalars().all()


@router.get("/orders", response_model=list[OrderRead])
async def list_orders(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    result = await db.execute(
        select(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc()).limit(200)
    )
    return result.scalars().all()


@router.get("/orders/{order_id}", response_model=OrderRead)
async def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    order = await _load_order(db, order_id)
    if user.role == UserRole.CUSTOMER:
        customer = await db.scalar(select(Customer).where(Customer.user_id == user.id))
        if customer is None or order.customer_id != customer.id:
            raise HTTPException(status_code=404, detail="Pedido no encontrado")
    elif user.role not in MANAGERS:
        raise HTTPException(status_code=403, detail="No tenés permisos para consultar pedidos")
    return order


@router.patch("/orders/{order_id}/status", response_model=OrderRead)
async def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    order = await _load_order(db, order_id)
    allowed = {
        OrderStatus.PENDING_REVIEW: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
        OrderStatus.CONFIRMED: {OrderStatus.CANCELLED},
    }
    if data.status not in allowed.get(order.status, set()):
        raise HTTPException(status_code=409, detail=f"No se puede pasar de {order.status.value} a {data.status.value} desde este módulo")
    order.status = data.status
    if data.admin_note is not None:
        order.admin_note = data.admin_note
    await db.commit()
    return await _load_order(db, order.id)
