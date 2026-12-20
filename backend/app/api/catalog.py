from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.catalog import Product, ProductVariant
from app.models.user import User, UserRole
from app.schemas.catalog import ProductCreate, ProductRead, VariantCreate, VariantRead, VariantUpdate

router = APIRouter(tags=["catalog"])
MANAGERS = (UserRole.ADMIN, UserRole.SUPERVISOR)


@router.get("/catalog")
async def public_catalog(db: AsyncSession = Depends(get_db)):
    products = (await db.execute(select(Product).where(Product.is_active.is_(True)).order_by(Product.name))).scalars().all()
    result = []
    for product in products:
        variants = (await db.execute(
            select(ProductVariant).where(
                ProductVariant.product_id == product.id,
                ProductVariant.is_active.is_(True),
            ).order_by(ProductVariant.name)
        )).scalars().all()
        result.append({
            "id": product.id, "name": product.name, "description": product.description,
            "category": product.category,
            "variants": [VariantRead.model_validate(v).model_dump(mode="json") for v in variants],
        })
    return result


@router.get("/products", response_model=list[ProductRead])
async def list_products(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    return (await db.execute(select(Product).order_by(Product.name))).scalars().all()


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    product = Product(**data.model_dump())
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@router.post("/products/{product_id}/variants", response_model=VariantRead, status_code=201)
async def create_variant(
    product_id: int,
    data: VariantCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    product = await db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    variant = ProductVariant(product_id=product_id, **data.model_dump())
    db.add(variant)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="El SKU ya está utilizado")
    await db.refresh(variant)
    return variant


@router.patch("/variants/{variant_id}", response_model=VariantRead)
async def update_variant(
    variant_id: int,
    data: VariantUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(*MANAGERS)),
):
    variant = await db.get(ProductVariant, variant_id)
    if variant is None:
        raise HTTPException(status_code=404, detail="Variante no encontrada")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(variant, key, value)
    await db.commit()
    await db.refresh(variant)
    return variant
