from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class VariantCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=180)
    attributes: dict[str, Any] = Field(default_factory=dict)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class VariantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    attributes: dict[str, Any] | None = None
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    is_active: bool | None = None


class VariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    sku: str
    name: str
    attributes: dict[str, Any]
    price: Decimal
    is_active: bool


class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str | None = None
    category: str | None = Field(default=None, max_length=100)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str | None
    category: str | None
    is_active: bool


class CustomerCreate(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=10, max_length=128)
    business_name: str | None = Field(default=None, max_length=180)
    phone: str | None = Field(default=None, max_length=50)
    tax_id: str | None = Field(default=None, max_length=30)


class CustomerRead(BaseModel):
    id: int
    user_id: int
    email: str
    full_name: str
    business_name: str | None
    phone: str | None
    tax_id: str | None
    is_active: bool
