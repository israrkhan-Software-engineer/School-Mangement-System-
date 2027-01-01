import enum
import uuid
from decimal import Decimal
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


class VehicleStatus(str, enum.Enum):
    ACTIVE = "active"
    MAINTENANCE = "maintenance"
    INACTIVE = "inactive"


class LoanStatus(str, enum.Enum):
    ISSUED = "issued"
    RETURNED = "returned"
    OVERDUE = "overdue"
    LOST = "lost"


class StockMovementType(str, enum.Enum):
    RECEIPT = "receipt"
    ISSUE = "issue"
    RETURN = "return"
    ADJUSTMENT = "adjustment"
    TRANSFER = "transfer"


class PurchaseRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ORDERED = "ordered"


class TransportVehicle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transport_vehicles"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    registration_number: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[VehicleStatus] = mapped_column(
        Enum(VehicleStatus, native_enum=False, length=32),
        default=VehicleStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "registration_number", name="uq_vehicle_registration"),
        UniqueConstraint("tenant_id", "id", name="uq_transport_vehicle_tenant_id"),
    )


class TransportDriver(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transport_drivers"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    license_number: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[VehicleStatus] = mapped_column(
        Enum(VehicleStatus, native_enum=False, length=32),
        default=VehicleStatus.ACTIVE, nullable=False
    )
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_transport_driver_tenant_id"),
    )


class TransportRoute(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transport_routes"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    driver_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_transport_route_code"),
        UniqueConstraint("tenant_id", "id", name="uq_transport_route_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "vehicle_id"], ["transport_vehicles.tenant_id", "transport_vehicles.id"],
            ondelete="SET NULL", name="fk_route_vehicle_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "driver_id"], ["transport_drivers.tenant_id", "transport_drivers.id"],
            ondelete="SET NULL", name="fk_route_driver_tenant",
        ),
    )


class TransportStop(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transport_stops"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    route_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    pickup_time: Mapped[time] = mapped_column(Time, nullable=True)
    dropoff_time: Mapped[time] = mapped_column(Time, nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "route_id", "sequence", name="uq_transport_stop_sequence"),
        UniqueConstraint("tenant_id", "id", name="uq_transport_stop_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "route_id"], ["transport_routes.tenant_id", "transport_routes.id"],
            ondelete="CASCADE", name="fk_transport_stop_route_tenant",
        ),
    )


class StudentTransportAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "support_student_transport_assignments"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    route_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    stop_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "student_id", name="uq_support_transport_student"),
        ForeignKeyConstraint(
            ["tenant_id", "student_id"], ["students.tenant_id", "students.id"],
            ondelete="CASCADE", name="fk_support_transport_student_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "route_id"], ["transport_routes.tenant_id", "transport_routes.id"],
            ondelete="CASCADE", name="fk_support_transport_route_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "stop_id"], ["transport_stops.tenant_id", "transport_stops.id"],
            ondelete="CASCADE", name="fk_support_transport_stop_tenant",
        ),
    )


class LibraryAuthor(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_authors"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)


class LibraryCategory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_categories"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_library_category_code"),
        UniqueConstraint("tenant_id", "id", name="uq_library_category_tenant_id"),
    )


class LibraryBook(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_books"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    author_name: Mapped[str] = mapped_column(String(200), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "identifier", name="uq_library_book_identifier"),
        UniqueConstraint("tenant_id", "id", name="uq_library_book_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "category_id"], ["library_categories.tenant_id", "library_categories.id"],
            ondelete="SET NULL", name="fk_library_book_category_tenant",
        ),
    )


class LibraryCopy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_copies"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    book_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    copy_identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "copy_identifier", name="uq_library_copy_identifier"),
        UniqueConstraint("tenant_id", "id", name="uq_library_copy_tenant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "book_id"], ["library_books.tenant_id", "library_books.id"],
            ondelete="CASCADE", name="fk_library_copy_book_tenant",
        ),
    )


class LibraryLoan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_support_loans"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    copy_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    borrower_type: Mapped[str] = mapped_column(String(20), nullable=False)
    borrower_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[LoanStatus] = mapped_column(
        Enum(LoanStatus, native_enum=False, length=32),
        default=LoanStatus.ISSUED, nullable=False
    )
    fine_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), default=0, nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "copy_id"], ["library_copies.tenant_id", "library_copies.id"],
            ondelete="CASCADE", name="fk_library_loan_copy_tenant",
        ),
    )


class LibraryReservation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "library_reservations"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    book_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    borrower_type: Mapped[str] = mapped_column(String(20), nullable=False)
    borrower_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "book_id"], ["library_books.tenant_id", "library_books.id"],
            ondelete="CASCADE", name="fk_library_reservation_book_tenant",
        ),
    )


class InventoryLocation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory_locations"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_inventory_location_code"),
        UniqueConstraint("tenant_id", "id", name="uq_inventory_location_tenant_id"),
    )


class InventoryItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory_items"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    minimum_stock: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), default=0, nullable=False)
    quantity_on_hand: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), default=0, nullable=False)
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_inventory_item_code"),
        UniqueConstraint("tenant_id", "id", name="uq_inventory_item_tenant_id"),
        CheckConstraint("quantity_on_hand >= 0", name="ck_inventory_quantity_nonnegative"),
    )


class InventoryMovement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory_movements"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    movement_type: Mapped[StockMovementType] = mapped_column(
        Enum(StockMovementType, native_enum=False, length=32), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_inventory_movement_quantity"),
        ForeignKeyConstraint(
            ["tenant_id", "item_id"], ["inventory_items.tenant_id", "inventory_items.id"],
            ondelete="CASCADE", name="fk_inventory_movement_item_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "location_id"], ["inventory_locations.tenant_id", "inventory_locations.id"],
            ondelete="SET NULL", name="fk_inventory_movement_location_tenant",
        ),
    )


class InventoryAsset(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory_assets"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    asset_tag: Mapped[str] = mapped_column(String(100), nullable=False)
    location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    condition: Mapped[str] = mapped_column(String(100), nullable=False)
    assigned_to: Mapped[str | None] = mapped_column(String(200), nullable=True)
    __table_args__ = (
        UniqueConstraint("tenant_id", "asset_tag", name="uq_inventory_asset_tag"),
        ForeignKeyConstraint(
            ["tenant_id", "item_id"], ["inventory_items.tenant_id", "inventory_items.id"],
            ondelete="CASCADE", name="fk_asset_item_tenant",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "location_id"], ["inventory_locations.tenant_id", "inventory_locations.id"],
            ondelete="SET NULL", name="fk_asset_location_tenant",
        ),
    )


class PurchaseRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "inventory_purchase_requests"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 2, asdecimal=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[PurchaseRequestStatus] = mapped_column(
        Enum(PurchaseRequestStatus, native_enum=False, length=32),
        default=PurchaseRequestStatus.PENDING, nullable=False
    )
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_purchase_quantity_positive"),
        ForeignKeyConstraint(
            ["tenant_id", "item_id"], ["inventory_items.tenant_id", "inventory_items.id"],
            ondelete="CASCADE", name="fk_purchase_request_item_tenant",
        ),
    )
