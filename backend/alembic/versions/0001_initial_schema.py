"""Initial ControlTaller schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


user_role = sa.Enum("ADMIN", "SUPERVISOR", "EMPLOYEE", "CUSTOMER", name="user_role")
order_status = sa.Enum(
    "PENDING_REVIEW", "CONFIRMED", "PLANNED", "IN_PRODUCTION", "READY",
    "PARTIALLY_DELIVERED", "DELIVERED", "CANCELLED", name="order_status"
)
inventory_item_type = sa.Enum("MATERIAL", "VARIANT", name="inventory_item_type")
inventory_movement_type = sa.Enum(
    "RECEIPT", "ISSUE", "ADJUSTMENT", "PRODUCTION_IN", name="inventory_movement_type"
)
production_status = sa.Enum("DRAFT", "RELEASED", "IN_PROGRESS", "COMPLETED", "CANCELLED", name="production_status")
production_entry_status = sa.Enum(
    "SUBMITTED", "PARTIALLY_APPROVED", "APPROVED", "REJECTED", name="production_entry_status"
)


def upgrade() -> None:
    bind = op.get_bind()
    for enum in (user_role, order_status, inventory_item_type, inventory_movement_type, production_status, production_entry_status):
        enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("category", sa.String(100)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_products_name", "products", ["name"])

    op.create_table(
        "product_variants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sku", sa.String(80), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("attributes", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("price", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("sku", name="uq_product_variants_sku"),
    )
    op.create_index("ix_product_variants_product_id", "product_variants", ["product_id"])
    op.create_index("ix_product_variants_sku", "product_variants", ["sku"])

    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("business_name", sa.String(180)),
        sa.Column("phone", sa.String(50)),
        sa.Column("tax_id", sa.String(30)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_customers_user_id", "customers", ["user_id"])

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("status", order_status, nullable=False),
        sa.Column("customer_note", sa.Text()),
        sa.Column("admin_note", sa.Text()),
        sa.Column("total", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"])
    op.create_index("ix_orders_status", "orders", ["status"])

    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("variant_id", sa.Integer(), sa.ForeignKey("product_variants.id"), nullable=False),
        sa.Column("sku_snapshot", sa.String(80), nullable=False),
        sa.Column("product_name_snapshot", sa.String(180), nullable=False),
        sa.Column("variant_name_snapshot", sa.String(180), nullable=False),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_total", sa.Numeric(14, 2), nullable=False),
        sa.Column("delivered_quantity", sa.Numeric(12, 3), nullable=False, server_default="0"),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])
    op.create_index("ix_order_items_variant_id", "order_items", ["variant_id"])

    op.create_table(
        "materials",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("unit", sa.String(30), nullable=False, server_default="unidad"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_materials_code", "materials", ["code"])
    op.create_index("ix_materials_name", "materials", ["name"])

    op.create_table(
        "inventory_balances",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("item_type", inventory_item_type, nullable=False),
        sa.Column("material_id", sa.Integer(), sa.ForeignKey("materials.id")),
        sa.Column("variant_id", sa.Integer(), sa.ForeignKey("product_variants.id")),
        sa.Column("quantity", sa.Numeric(14, 3), nullable=False, server_default="0"),
        sa.CheckConstraint(
            "(item_type = 'MATERIAL' AND material_id IS NOT NULL AND variant_id IS NULL) OR "
            "(item_type = 'VARIANT' AND variant_id IS NOT NULL AND material_id IS NULL)",
            name="ck_inventory_balance_item",
        ),
    )

    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("item_type", inventory_item_type, nullable=False),
        sa.Column("material_id", sa.Integer(), sa.ForeignKey("materials.id")),
        sa.Column("variant_id", sa.Integer(), sa.ForeignKey("product_variants.id")),
        sa.Column("movement_type", inventory_movement_type, nullable=False),
        sa.Column("delta", sa.Numeric(14, 3), nullable=False),
        sa.Column("reference", sa.String(120)),
        sa.Column("note", sa.Text()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "production_orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("status", production_status, nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("code"),
    )
    op.create_index("ix_production_orders_code", "production_orders", ["code"])

    op.create_table(
        "production_order_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("production_order_id", sa.Integer(), sa.ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("variant_id", sa.Integer(), sa.ForeignKey("product_variants.id"), nullable=False),
        sa.Column("target_quantity", sa.Numeric(12, 3), nullable=False),
    )
    op.create_index("ix_production_order_items_production_order_id", "production_order_items", ["production_order_id"])
    op.create_index("ix_production_order_items_variant_id", "production_order_items", ["variant_id"])

    op.create_table(
        "production_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("production_order_item_id", sa.Integer(), sa.ForeignKey("production_order_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("assigned_quantity", sa.Numeric(12, 3), nullable=False),
    )
    op.create_index("ix_production_assignments_production_order_item_id", "production_assignments", ["production_order_item_id"])
    op.create_index("ix_production_assignments_employee_id", "production_assignments", ["employee_id"])

    op.create_table(
        "daily_production_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("production_assignments.id"), nullable=False),
        sa.Column("production_date", sa.Date(), nullable=False),
        sa.Column("reported_quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("approved_quantity", sa.Numeric(12, 3), nullable=False, server_default="0"),
        sa.Column("status", production_entry_status, nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("submitted_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_daily_production_entries_assignment_id", "daily_production_entries", ["assignment_id"])


def downgrade() -> None:
    op.drop_index("ix_daily_production_entries_assignment_id", table_name="daily_production_entries")
    op.drop_table("daily_production_entries")
    op.drop_index("ix_production_assignments_employee_id", table_name="production_assignments")
    op.drop_index("ix_production_assignments_production_order_item_id", table_name="production_assignments")
    op.drop_table("production_assignments")
    op.drop_index("ix_production_order_items_variant_id", table_name="production_order_items")
    op.drop_index("ix_production_order_items_production_order_id", table_name="production_order_items")
    op.drop_table("production_order_items")
    op.drop_index("ix_production_orders_code", table_name="production_orders")
    op.drop_table("production_orders")
    op.drop_table("inventory_movements")
    op.drop_table("inventory_balances")
    op.drop_index("ix_materials_name", table_name="materials")
    op.drop_index("ix_materials_code", table_name="materials")
    op.drop_table("materials")
    op.drop_index("ix_order_items_variant_id", table_name="order_items")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_table("order_items")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_index("ix_orders_customer_id", table_name="orders")
    op.drop_table("orders")
    op.drop_index("ix_customers_user_id", table_name="customers")
    op.drop_table("customers")
    op.drop_index("ix_product_variants_sku", table_name="product_variants")
    op.drop_index("ix_product_variants_product_id", table_name="product_variants")
    op.drop_table("product_variants")
    op.drop_index("ix_products_name", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
    for enum in (production_entry_status, production_status, inventory_movement_type, inventory_item_type, order_status, user_role):
        enum.drop(op.get_bind(), checkfirst=True)
