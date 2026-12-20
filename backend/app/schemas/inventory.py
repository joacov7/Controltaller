from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class MovementType(str, Enum):
    RECEIPT = "RECEIPT"
    ISSUE = "ISSUE"
    ADJUSTMENT = "ADJUSTMENT"


class MaterialCreate(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=2, max_length=180)
    unit: str = Field(default="unidad", min_length=1, max_length=30)


class MaterialUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    unit: str | None = Field(default=None, min_length=1, max_length=30)
    is_active: bool | None = None


class MovementCreate(BaseModel):
    movement_type: MovementType
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    note: str | None = Field(default=None, max_length=2000)
    reference: str | None = Field(default=None, max_length=120)


class AdjustmentCreate(BaseModel):
    delta: Decimal = Field(ne=0, max_digits=14, decimal_places=3)
    note: str = Field(min_length=2, max_length=2000)
    reference: str | None = Field(default=None, max_length=120)


class MaterialRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    unit: str
    is_active: bool


class BalanceRead(BaseModel):
    item_type: str
    item_id: int
    code: str
    name: str
    unit: str
    quantity: Decimal


class MovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    item_type: str
    material_id: int | None
    variant_id: int | None
    movement_type: str
    delta: Decimal
    reference: str | None
    note: str | None
    created_by: int
    created_at: datetime
