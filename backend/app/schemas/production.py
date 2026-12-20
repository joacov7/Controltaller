from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.production import EntryStatus, ProductionStatus


class ProductionItemCreate(BaseModel):
    variant_id: int = Field(gt=0)
    target_quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class ProductionOrderCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    note: str | None = Field(default=None, max_length=2000)
    items: list[ProductionItemCreate] = Field(min_length=1, max_length=100)


class AssignmentCreate(BaseModel):
    production_order_item_id: int = Field(gt=0)
    employee_id: int = Field(gt=0)
    assigned_quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class DailyEntryCreate(BaseModel):
    assignment_id: int = Field(gt=0)
    production_date: date
    reported_quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    note: str | None = Field(default=None, max_length=2000)


class DailyEntryReview(BaseModel):
    approved_quantity: Decimal = Field(ge=0, max_digits=12, decimal_places=3)
    note: str | None = Field(default=None, max_length=2000)


class ProductionOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    status: ProductionStatus
    note: str | None
    created_by: int
    created_at: datetime


class AssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    production_order_item_id: int
    employee_id: int
    assigned_quantity: Decimal


class DailyEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    assignment_id: int
    production_date: date
    reported_quantity: Decimal
    approved_quantity: Decimal
    status: EntryStatus
    note: str | None
    submitted_by: int
    reviewed_by: int | None
    reviewed_at: datetime | None
