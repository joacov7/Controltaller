from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.catalog import Product, ProductVariant
from app.models.inventory import (
    InventoryBalance, InventoryItemType, InventoryMovement,
    InventoryMovementType, Material,
)
from app.models.user import User, UserRole
from app.schemas.inventory import (
    AdjustmentCreate, BalanceRead, MaterialCreate, MaterialRead,
    MaterialUpdate, MovementCreate, MovementRead,
)

router = APIRouter(prefix="/inventory", tags=["inventory"])
MANAGERS = (UserRole.ADMIN, UserRole.SUPERVISOR)


async def _record(db: AsyncSession, user: User, item_type: InventoryItemType,
                  item_id: int, movement_type: InventoryMovementType,
                  delta: Decimal, note: str | None, reference: str | None):
    filters = [InventoryBalance.item_type == item_type]
    filters.append(InventoryBalance.material_id == item_id if item_type == InventoryItemType.MATERIAL
                   else InventoryBalance.variant_id == item_id)
    balance = await db.scalar(select(InventoryBalance).where(*filters).with_for_update())
    if balance is None:
        balance = InventoryBalance(
            item_type=item_type,
            material_id=item_id if item_type == InventoryItemType.MATERIAL else None,
            variant_id=item_id if item_type == InventoryItemType.VARIANT else None,
            quantity=Decimal("0"),
        )
        db.add(balance)
        await db.flush()
    new_quantity = balance.quantity + delta
    if new_quantity < 0:
        raise HTTPException(status_code=409, detail="Stock insuficiente para registrar esa salida")
    balance.quantity = new_quantity
    movement = InventoryMovement(
        item_type=item_type,
        material_id=item_id if item_type == InventoryItemType.MATERIAL else None,
        variant_id=item_id if item_type == InventoryItemType.VARIANT else None,
        movement_type=movement_type, delta=delta, note=note,
        reference=reference, created_by=user.id,
    )
    db.add(movement)
    return movement


@router.get("/materials", response_model=list[MaterialRead])
async def list_materials(db: AsyncSession = Depends(get_db),
                         _: User = Depends(require_roles(*MANAGERS))):
    return (await db.execute(select(Material).order_by(Material.name))).scalars().all()


@router.post("/materials", response_model=MaterialRead, status_code=201)
async def create_material(data: MaterialCreate, db: AsyncSession = Depends(get_db),
                          _: User = Depends(require_roles(*MANAGERS))):
    material = Material(**data.model_dump())
    db.add(material)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="El código de material ya existe")
    await db.refresh(material)
    return material


@router.patch("/materials/{material_id}", response_model=MaterialRead)
async def update_material(material_id: int, data: MaterialUpdate,
                          db: AsyncSession = Depends(get_db),
                          _: User = Depends(require_roles(*MANAGERS))):
    material = await db.get(Material, material_id)
    if material is None:
        raise HTTPException(status_code=404, detail="Material no encontrado")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(material, key, value)
    await db.commit()
    await db.refresh(material)
    return material


@router.get("/balances", response_model=list[BalanceRead])
async def list_balances(db: AsyncSession = Depends(get_db),
                        _: User = Depends(require_roles(*MANAGERS))):
    rows = []
    material_rows = await db.execute(
        select(InventoryBalance, Material).join(Material, Material.id == InventoryBalance.material_id)
        .where(InventoryBalance.item_type == InventoryItemType.MATERIAL).order_by(Material.name)
    )
    for balance, material in material_rows:
        rows.append(BalanceRead(item_type="MATERIAL", item_id=material.id, code=material.code,
                                name=material.name, unit=material.unit, quantity=balance.quantity))
    variant_rows = await db.execute(
        select(InventoryBalance, ProductVariant, Product)
        .join(ProductVariant, ProductVariant.id == InventoryBalance.variant_id)
        .join(Product, Product.id == ProductVariant.product_id)
        .where(InventoryBalance.item_type == InventoryItemType.VARIANT).order_by(Product.name, ProductVariant.name)
    )
    for balance, variant, product in variant_rows:
        rows.append(BalanceRead(item_type="VARIANT", item_id=variant.id, code=variant.sku,
                                name=f"{product.name} · {variant.name}", unit="unidad", quantity=balance.quantity))
    return rows


@router.get("/movements", response_model=list[MovementRead])
async def list_movements(db: AsyncSession = Depends(get_db),
                         _: User = Depends(require_roles(*MANAGERS))):
    return (await db.execute(select(InventoryMovement).order_by(InventoryMovement.created_at.desc()).limit(300))).scalars().all()


async def _movement(item_type: InventoryItemType, item_id: int, data: MovementCreate,
                    user: User, db: AsyncSession):
    if data.movement_type == "ADJUSTMENT":
        raise HTTPException(status_code=422, detail="Usá el endpoint de ajuste con diferencia explícita")
    if item_type == InventoryItemType.MATERIAL:
        item = await db.get(Material, item_id)
    else:
        item = await db.get(ProductVariant, item_id)
    if item is None or not item.is_active:
        raise HTTPException(status_code=404, detail="Artículo inexistente o inactivo")
    delta = data.quantity if data.movement_type == "RECEIPT" else -data.quantity
    movement = await _record(db, user, item_type, item_id,
                             InventoryMovementType(data.movement_type), delta, data.note, data.reference)
    await db.commit()
    await db.refresh(movement)
    return movement


@router.post("/materials/{material_id}/movements", response_model=MovementRead, status_code=201)
async def material_movement(material_id: int, data: MovementCreate,
                            user: User = Depends(require_roles(*MANAGERS)),
                            db: AsyncSession = Depends(get_db)):
    return await _movement(InventoryItemType.MATERIAL, material_id, data, user, db)


@router.post("/variants/{variant_id}/movements", response_model=MovementRead, status_code=201)
async def variant_movement(variant_id: int, data: MovementCreate,
                           user: User = Depends(require_roles(*MANAGERS)),
                           db: AsyncSession = Depends(get_db)):
    return await _movement(InventoryItemType.VARIANT, variant_id, data, user, db)


@router.post("/materials/{material_id}/adjustments", response_model=MovementRead, status_code=201)
async def material_adjustment(material_id: int, data: AdjustmentCreate,
                              user: User = Depends(require_roles(*MANAGERS)),
                              db: AsyncSession = Depends(get_db)):
    if await db.get(Material, material_id) is None:
        raise HTTPException(status_code=404, detail="Material no encontrado")
    movement = await _record(db, user, InventoryItemType.MATERIAL, material_id,
                             InventoryMovementType.ADJUSTMENT, data.delta, data.note, data.reference)
    await db.commit()
    await db.refresh(movement)
    return movement


@router.post("/variants/{variant_id}/adjustments", response_model=MovementRead, status_code=201)
async def variant_adjustment(variant_id: int, data: AdjustmentCreate,
                             user: User = Depends(require_roles(*MANAGERS)),
                             db: AsyncSession = Depends(get_db)):
    if await db.get(ProductVariant, variant_id) is None:
        raise HTTPException(status_code=404, detail="Variante no encontrada")
    movement = await _record(db, user, InventoryItemType.VARIANT, variant_id,
                             InventoryMovementType.ADJUSTMENT, data.delta, data.note, data.reference)
    await db.commit()
    await db.refresh(movement)
    return movement
