from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.supporting_services import (
    PurchaseRequestStatus,
    StockMovementType,
    VehicleStatus,
)


class VehicleCreate(BaseModel):
    registration_number: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    capacity: int = Field(gt=0)


class DriverCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    phone: str = Field(min_length=5, max_length=50)
    license_number: str = Field(min_length=1, max_length=100)


class RouteCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    vehicle_id: UUID | None = None
    driver_id: UUID | None = None
    capacity: int = Field(gt=0)


class StopCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sequence: int = Field(ge=1)
    pickup_time: str | None = None
    dropoff_time: str | None = None


class TransportAssignmentCreate(BaseModel):
    student_id: UUID
    route_id: UUID
    stop_id: UUID


class LibraryCategoryCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class LibraryBookCreate(BaseModel):
    category_id: UUID | None = None
    title: str = Field(min_length=1, max_length=300)
    identifier: str = Field(min_length=1, max_length=100)
    author_name: str = Field(min_length=1, max_length=200)


class LibraryCopyCreate(BaseModel):
    copy_identifier: str = Field(min_length=1, max_length=100)


class LibraryLoanCreate(BaseModel):
    copy_id: UUID
    borrower_type: str = Field(pattern=r"^(student|staff)$")
    borrower_id: UUID
    due_days: int = Field(default=14, ge=1, le=365)


class LibraryReturn(BaseModel):
    fine_amount: Decimal = Field(default=0, ge=0)


class LibraryReservationCreate(BaseModel):
    book_id: UUID
    borrower_type: str = Field(pattern=r"^(student|staff)$")
    borrower_id: UUID


class InventoryLocationCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class InventoryItemCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=50)
    minimum_stock: Decimal = Field(default=0, ge=0)


class InventoryMovementCreate(BaseModel):
    item_id: UUID
    location_id: UUID | None = None
    movement_type: StockMovementType
    quantity: Decimal = Field(gt=0)
    reference: str | None = Field(default=None, max_length=200)
    reason: str | None = Field(default=None, max_length=4000)


class InventoryAssetCreate(BaseModel):
    item_id: UUID
    asset_tag: str = Field(min_length=1, max_length=100)
    location_id: UUID | None = None
    condition: str = Field(min_length=1, max_length=100)
    assigned_to: str | None = Field(default=None, max_length=200)


class PurchaseRequestCreate(BaseModel):
    item_id: UUID
    quantity: Decimal = Field(gt=0)
    reason: str = Field(min_length=3, max_length=4000)


class PurchaseRequestReview(BaseModel):
    status: PurchaseRequestStatus
