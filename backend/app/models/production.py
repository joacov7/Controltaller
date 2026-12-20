import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ProductionStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    RELEASED = "RELEASED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class EntryStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    PARTIALLY_APPROVED = "PARTIALLY_APPROVED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ProductionOrder(Base):
    __tablename__ = "production_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    status: Mapped[ProductionStatus] = mapped_column(Enum(ProductionStatus, name="production_status"), default=ProductionStatus.DRAFT, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductionOrderItem(Base):
    __tablename__ = "production_order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    production_order_id: Mapped[int] = mapped_column(ForeignKey("production_orders.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), index=True)
    target_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)


class ProductionAssignment(Base):
    __tablename__ = "production_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    production_order_item_id: Mapped[int] = mapped_column(ForeignKey("production_order_items.id", ondelete="CASCADE"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assigned_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)


class DailyProductionEntry(Base):
    __tablename__ = "daily_production_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    assignment_id: Mapped[int] = mapped_column(ForeignKey("production_assignments.id"), index=True)
    production_date: Mapped[date] = mapped_column(Date, nullable=False)
    reported_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    approved_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=0, nullable=False)
    status: Mapped[EntryStatus] = mapped_column(Enum(EntryStatus, name="production_entry_status"), default=EntryStatus.SUBMITTED, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
