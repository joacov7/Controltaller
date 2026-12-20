from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.orders import OrderStatus


class OrderItemCreate(BaseModel):
    variant_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(min_length=1, max_length=100)
    customer_note: str | None = Field(default=None, max_length=2000)


class OrderStatusUpdate(BaseModel):
    status: OrderStatus
    admin_note: str | None = Field(default=None, max_length=2000)


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    variant_id: int
    sku_snapshot: str
    product_name_snapshot: str
    variant_name_snapshot: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal
    delivered_quantity: Decimal


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    status: OrderStatus
    customer_note: str | None
    admin_note: str | None
    total: Decimal
    created_at: datetime
    items: list[OrderItemRead]
