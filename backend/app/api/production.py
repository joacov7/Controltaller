from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.catalog import Product, ProductVariant
from app.models.inventory import InventoryItemType, InventoryMovementType
from app.models.production import (
    DailyProductionEntry, EntryStatus, ProductionAssignment, ProductionOrder,
    ProductionOrderItem, ProductionStatus,
)
from app.models.user import User, UserRole
from app.schemas.production import (
    AssignmentCreate, AssignmentRead, DailyEntryCreate, DailyEntryRead,
    DailyEntryReview, ProductionOrderCreate, ProductionOrderRead,
)

router = APIRouter(prefix="/production", tags=["production"])
MANAGERS = (UserRole.ADMIN, UserRole.SUPERVISOR)


@router.post("/orders", response_model=ProductionOrderRead, status_code=201)
async def create_production_order(data: ProductionOrderCreate, user: User = Depends(require_roles(*MANAGERS)),
                                  db: AsyncSession = Depends(get_db)):
    if await db.scalar(select(ProductionOrder).where(ProductionOrder.code == data.code)):
        raise HTTPException(status_code=409, detail="El código de orden ya existe")
    ids = {item.variant_id for item in data.items}
    variants = (await db.execute(select(ProductVariant).join(Product).where(
        ProductVariant.id.in_(ids), ProductVariant.is_active.is_(True), Product.is_active.is_(True)
    ))).scalars().all()
    if len(variants) != len(ids):
        raise HTTPException(status_code=422, detail="Hay variantes inexistentes o inactivas")
    order = ProductionOrder(code=data.code, note=data.note, created_by=user.id)
    db.add(order)
    await db.flush()
    for item in data.items:
        db.add(ProductionOrderItem(production_order_id=order.id, **item.model_dump()))
    await db.commit()
    await db.refresh(order)
    return order


@router.get("/orders", response_model=list[ProductionOrderRead])
async def list_production_orders(db: AsyncSession = Depends(get_db),
                                 _: User = Depends(require_roles(*MANAGERS))):
    return (await db.execute(select(ProductionOrder).order_by(ProductionOrder.created_at.desc()).limit(200))).scalars().all()


@router.post("/orders/{order_id}/release", response_model=ProductionOrderRead)
async def release_order(order_id: int, db: AsyncSession = Depends(get_db),
                        _: User = Depends(require_roles(*MANAGERS))):
    order = await db.get(ProductionOrder, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    if order.status != ProductionStatus.DRAFT:
        raise HTTPException(status_code=409, detail="Solo se pueden liberar órdenes en borrador")
    order.status = ProductionStatus.RELEASED
    await db.commit()
    await db.refresh(order)
    return order


@router.get("/order-items")
async def list_production_order_items(db: AsyncSession = Depends(get_db),
                                      _: User = Depends(require_roles(*MANAGERS))):
    rows = (await db.execute(
        select(ProductionOrderItem, ProductionOrder, ProductVariant)
        .join(ProductionOrder, ProductionOrder.id == ProductionOrderItem.production_order_id)
        .join(ProductVariant, ProductVariant.id == ProductionOrderItem.variant_id)
        .order_by(ProductionOrder.id.desc(), ProductionOrderItem.id)
    )).all()
    return [{
        "id": item.id, "production_order_id": order.id, "order_code": order.code,
        "order_status": order.status.value, "variant_id": variant.id,
        "sku": variant.sku, "variant_name": variant.name,
        "target_quantity": item.target_quantity,
    } for item, order, variant in rows]


@router.post("/assignments", response_model=AssignmentRead, status_code=201)
async def create_assignment(data: AssignmentCreate, db: AsyncSession = Depends(get_db),
                            _: User = Depends(require_roles(*MANAGERS))):
    item = await db.scalar(
        select(ProductionOrderItem)
        .where(ProductionOrderItem.id == data.production_order_item_id)
        .with_for_update()
    )
    employee = await db.get(User, data.employee_id)
    if item is None or employee is None or employee.role != UserRole.EMPLOYEE or not employee.is_active:
        raise HTTPException(status_code=422, detail="Ítem de orden o empleado inválido")
    order = await db.get(ProductionOrder, item.production_order_id)
    if order.status not in (ProductionStatus.RELEASED, ProductionStatus.IN_PROGRESS):
        raise HTTPException(status_code=409, detail="La orden debe estar liberada")
    assigned_total = await db.scalar(
        select(func.coalesce(func.sum(ProductionAssignment.assigned_quantity), 0))
        .where(ProductionAssignment.production_order_item_id == item.id)
    )
    if Decimal(str(assigned_total or 0)) + data.assigned_quantity > item.target_quantity:
        raise HTTPException(
            status_code=409,
            detail="La cantidad asignada supera el objetivo de producción",
        )
    assignment = ProductionAssignment(**data.model_dump())
    order.status = ProductionStatus.IN_PROGRESS
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)
    return assignment


@router.get("/assignments", response_model=list[AssignmentRead])
async def list_assignments(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    query = select(ProductionAssignment).order_by(ProductionAssignment.id.desc())
    if user.role == UserRole.EMPLOYEE:
        query = query.where(ProductionAssignment.employee_id == user.id)
    elif user.role not in MANAGERS:
        raise HTTPException(status_code=403, detail="No tenés permisos")
    return (await db.execute(query.limit(300))).scalars().all()


@router.post("/daily-entries", response_model=DailyEntryRead, status_code=201)
async def submit_daily_entry(data: DailyEntryCreate, user: User = Depends(get_current_user),
                             db: AsyncSession = Depends(get_db)):
    assignment = await db.scalar(
        select(ProductionAssignment)
        .where(ProductionAssignment.id == data.assignment_id)
        .with_for_update()
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Asignación no encontrada")
    if user.role == UserRole.EMPLOYEE and assignment.employee_id != user.id:
        raise HTTPException(status_code=403, detail="Solo podés informar tu propia asignación")
    if user.role not in (UserRole.EMPLOYEE, *MANAGERS):
        raise HTTPException(status_code=403, detail="No tenés permisos")
    reported_total = await db.scalar(
        select(func.coalesce(func.sum(DailyProductionEntry.reported_quantity), 0))
        .where(DailyProductionEntry.assignment_id == assignment.id)
    )
    if Decimal(str(reported_total or 0)) + data.reported_quantity > assignment.assigned_quantity:
        raise HTTPException(
            status_code=409,
            detail="La cantidad informada supera el saldo de la asignación",
        )
    entry = DailyProductionEntry(**data.model_dump(), submitted_by=user.id)
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


@router.get("/daily-entries", response_model=list[DailyEntryRead])
async def list_daily_entries(db: AsyncSession = Depends(get_db),
                             _: User = Depends(require_roles(*MANAGERS))):
    return (await db.execute(select(DailyProductionEntry).order_by(
        DailyProductionEntry.created_at.desc()).limit(300))).scalars().all()


@router.post("/daily-entries/{entry_id}/review", response_model=DailyEntryRead)
async def review_daily_entry(entry_id: int, data: DailyEntryReview, user: User = Depends(require_roles(*MANAGERS)),
                             db: AsyncSession = Depends(get_db)):
    entry = await db.scalar(select(DailyProductionEntry).where(
        DailyProductionEntry.id == entry_id).with_for_update())
    if entry is None:
        raise HTTPException(status_code=404, detail="Parte diario no encontrado")
    if entry.status != EntryStatus.SUBMITTED:
        raise HTTPException(status_code=409, detail="Este parte ya fue revisado")
    if data.approved_quantity > entry.reported_quantity:
        raise HTTPException(status_code=422, detail="No podés aprobar más unidades que las informadas")
    assignment = await db.scalar(
        select(ProductionAssignment)
        .where(ProductionAssignment.id == entry.assignment_id)
        .with_for_update()
    )
    order_item = await db.get(ProductionOrderItem, assignment.production_order_item_id)
    already_approved = await db.scalar(
        select(func.coalesce(func.sum(DailyProductionEntry.approved_quantity), 0))
        .where(
            DailyProductionEntry.assignment_id == assignment.id,
            DailyProductionEntry.id != entry.id,
        )
    )
    if Decimal(str(already_approved or 0)) + data.approved_quantity > assignment.assigned_quantity:
        raise HTTPException(
            status_code=409,
            detail="La cantidad aprobada supera el total asignado",
        )
    if data.approved_quantity > 0:
        from app.api.inventory import _record
        await _record(db, user, InventoryItemType.VARIANT, order_item.variant_id,
                      InventoryMovementType.PRODUCTION_IN, data.approved_quantity,
                      data.note or "Ingreso por aprobación de parte diario", f"Parte #{entry.id}")
    entry.approved_quantity = data.approved_quantity
    entry.status = (EntryStatus.REJECTED if data.approved_quantity == 0 else
                    EntryStatus.APPROVED if data.approved_quantity == entry.reported_quantity else
                    EntryStatus.PARTIALLY_APPROVED)
    entry.note = data.note or entry.note
    entry.reviewed_by = user.id
    entry.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(entry)
    return entry
