from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.supporting_services import (
    InventoryAsset,
    InventoryItem,
    InventoryLocation,
    InventoryMovement,
    LibraryBook,
    LibraryCategory,
    LibraryCopy,
    LibraryLoan,
    LibraryReservation,
    LoanStatus,
    PurchaseRequest,
    PurchaseRequestStatus,
    StockMovementType,
    StudentTransportAssignment,
    TransportDriver,
    TransportRoute,
    TransportStop,
    TransportVehicle,
)
from app.models.school_academic import Staff, Student
from app.models.school_identity import SchoolUser
from app.services.audit import record_audit_event


class SupportingModuleError(Exception):
    pass


def _audit(db: Session, *, actor: SchoolUser, tenant_id: UUID, action: str,
           target_type: str, target_id: UUID, metadata: dict | None = None):
    record_audit_event(
        db,
        actor_id=actor.id,
        actor_type="school_user",
        tenant_id=tenant_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata,
    )


def _create(db: Session, *, model, tenant_id: UUID, actor: SchoolUser,
            action: str, data: dict):
    item = model(tenant_id=tenant_id, **data)
    db.add(item)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action=action,
           target_type=model.__tablename__, target_id=item.id)
    db.commit()
    db.refresh(item)
    return item


def _list(db: Session, *, model, tenant_id: UUID):
    return db.scalars(
        select(model)
        .where(model.tenant_id == tenant_id)
        .order_by(model.created_at.desc())
    ).all()


def create_vehicle(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(TransportVehicle).where(
        TransportVehicle.tenant_id == tenant_id,
        TransportVehicle.registration_number == data["registration_number"],
    ))
    if existing:
        raise SupportingModuleError("Vehicle registration already exists")
    return _create(db, model=TransportVehicle, tenant_id=tenant_id, actor=actor,
                   action="transport_vehicle.created", data=data)


def create_driver(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    return _create(db, model=TransportDriver, tenant_id=tenant_id, actor=actor,
                   action="transport_driver.created", data=data)


def create_route(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(TransportRoute).where(
        TransportRoute.tenant_id == tenant_id,
        TransportRoute.code == data["code"],
    ))
    if existing:
        raise SupportingModuleError("Route code already exists")
    if data["vehicle_id"]:
        vehicle = db.get(TransportVehicle, data["vehicle_id"])
        if vehicle is None or vehicle.tenant_id != tenant_id:
            raise SupportingModuleError("Vehicle not found")
        if data["capacity"] > vehicle.capacity:
            raise SupportingModuleError("Route capacity exceeds vehicle capacity")
    if data["driver_id"]:
        driver = db.get(TransportDriver, data["driver_id"])
        if driver is None or driver.tenant_id != tenant_id:
            raise SupportingModuleError("Driver not found")
    return _create(db, model=TransportRoute, tenant_id=tenant_id, actor=actor,
                   action="transport_route.created", data=data)


def create_stop(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                route_id: UUID, data: dict):
    route = db.get(TransportRoute, route_id)
    if route is None or route.tenant_id != tenant_id:
        raise SupportingModuleError("Route not found")
    existing = db.scalar(select(TransportStop).where(
        TransportStop.tenant_id == tenant_id,
        TransportStop.route_id == route_id,
        TransportStop.sequence == data["sequence"],
    ))
    if existing:
        raise SupportingModuleError("Stop sequence already exists")
    from datetime import time
    parsed = dict(data)
    for key in ("pickup_time", "dropoff_time"):
        if parsed[key]:
            parsed[key] = time.fromisoformat(parsed[key])
    return _create(
        db,
        model=TransportStop,
        tenant_id=tenant_id,
        actor=actor,
        action="transport_stop.created",
        data={"route_id": route_id, **parsed},
    )


def assign_transport(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    student = db.get(Student, data["student_id"])
    route = db.get(TransportRoute, data["route_id"])
    stop = db.get(TransportStop, data["stop_id"])
    if (
        student is None or route is None or stop is None
        or student.tenant_id != tenant_id
        or route.tenant_id != tenant_id
        or stop.tenant_id != tenant_id
        or stop.route_id != route.id
    ):
        raise SupportingModuleError("Student, route, or stop not found")
    assignments = db.scalar(
        select(StudentTransportAssignment).where(
            StudentTransportAssignment.tenant_id == tenant_id,
            StudentTransportAssignment.route_id == route.id,
        )
    )
    occupied = db.execute(
        select(StudentTransportAssignment).where(
            StudentTransportAssignment.tenant_id == tenant_id,
            StudentTransportAssignment.route_id == route.id,
        )
    ).scalars().all()
    if len(occupied) >= route.capacity:
        raise SupportingModuleError("Route capacity exceeded")
    existing = db.scalar(
        select(StudentTransportAssignment).where(
            StudentTransportAssignment.tenant_id == tenant_id,
            StudentTransportAssignment.student_id == student.id,
        )
    )
    if existing:
        raise SupportingModuleError("Student transport assignment already exists")
    return _create(
        db,
        model=StudentTransportAssignment,
        tenant_id=tenant_id,
        actor=actor,
        action="transport_student_assigned",
        data=data,
    )


def list_vehicles(db: Session, *, tenant_id: UUID):
    return _list(db, model=TransportVehicle, tenant_id=tenant_id)


def list_drivers(db: Session, *, tenant_id: UUID):
    return _list(db, model=TransportDriver, tenant_id=tenant_id)


def list_routes(db: Session, *, tenant_id: UUID):
    return _list(db, model=TransportRoute, tenant_id=tenant_id)


def list_library_categories(db: Session, *, tenant_id: UUID):
    return _list(db, model=LibraryCategory, tenant_id=tenant_id)


def list_library_books(db: Session, *, tenant_id: UUID):
    return _list(db, model=LibraryBook, tenant_id=tenant_id)


def list_library_loans(db: Session, *, tenant_id: UUID):
    return _list(db, model=LibraryLoan, tenant_id=tenant_id)


def list_inventory_items(db: Session, *, tenant_id: UUID):
    return _list(db, model=InventoryItem, tenant_id=tenant_id)


def create_library_category(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    from app.models.supporting_services import LibraryCategory
    existing = db.scalar(select(LibraryCategory).where(
        LibraryCategory.tenant_id == tenant_id,
        LibraryCategory.code == data["code"],
    ))
    if existing:
        raise SupportingModuleError("Library category code already exists")
    return _create(db, model=LibraryCategory, tenant_id=tenant_id, actor=actor,
                   action="library_category.created", data=data)


def create_library_book(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(LibraryBook).where(
        LibraryBook.tenant_id == tenant_id,
        LibraryBook.identifier == data["identifier"],
    ))
    if existing:
        raise SupportingModuleError("Book identifier already exists")
    return _create(db, model=LibraryBook, tenant_id=tenant_id, actor=actor,
                   action="library_book.created", data=data)


def create_library_copy(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                        book_id: UUID, data: dict):
    book = db.get(LibraryBook, book_id)
    if book is None or book.tenant_id != tenant_id:
        raise SupportingModuleError("Library book not found")
    copy = LibraryCopy(
        tenant_id=tenant_id,
        book_id=book_id,
        copy_identifier=data["copy_identifier"],
        is_available=True,
    )
    db.add(copy)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="library_copy.created",
           target_type="library_copy", target_id=copy.id)
    db.commit()
    db.refresh(copy)
    return copy


def issue_library_loan(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    copy = db.get(LibraryCopy, data["copy_id"])
    if copy is None or copy.tenant_id != tenant_id:
        raise SupportingModuleError("Library copy not found")
    if not copy.is_available:
        raise SupportingModuleError("Library copy is not available")
    if data["borrower_type"] == "student":
        borrower = db.get(Student, data["borrower_id"])
        if borrower is None or borrower.tenant_id != tenant_id:
            raise SupportingModuleError("Library borrower is outside the tenant")
    elif data["borrower_type"] == "staff":
        borrower = db.get(Staff, data["borrower_id"])
        if borrower is None or borrower.tenant_id != tenant_id:
            raise SupportingModuleError("Library borrower is outside the tenant")
    now = datetime.now(timezone.utc)
    loan = LibraryLoan(
        tenant_id=tenant_id,
        copy_id=copy.id,
        borrower_type=data["borrower_type"],
        borrower_id=data["borrower_id"],
        issued_at=now,
        due_at=now + timedelta(days=data["due_days"]),
        status=LoanStatus.ISSUED,
    )
    copy.is_available = False
    db.add(loan)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="library_loan.issued",
           target_type="library_support_loan", target_id=loan.id)
    db.commit()
    db.refresh(loan)
    return loan


def return_library_loan(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                        loan_id: UUID, fine_amount):
    loan = db.get(LibraryLoan, loan_id)
    if loan is None or loan.tenant_id != tenant_id:
        raise SupportingModuleError("Library loan not found")
    if loan.status == LoanStatus.RETURNED:
        raise SupportingModuleError("Loan is already returned")
    copy = db.get(LibraryCopy, loan.copy_id)
    loan.status = LoanStatus.RETURNED
    loan.returned_at = datetime.now(timezone.utc)
    loan.fine_amount = fine_amount
    if copy:
        copy.is_available = True
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="library_loan.returned",
           target_type="library_support_loan", target_id=loan.id)
    db.commit()
    db.refresh(loan)
    return loan


def create_library_reservation(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    book = db.get(LibraryBook, data["book_id"])
    if book is None or book.tenant_id != tenant_id:
        raise SupportingModuleError("Library book not found")
    return _create(db, model=LibraryReservation, tenant_id=tenant_id, actor=actor,
                   action="library_reservation.created", data=data)


def create_inventory_location(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(InventoryLocation).where(
        InventoryLocation.tenant_id == tenant_id,
        InventoryLocation.code == data["code"],
    ))
    if existing:
        raise SupportingModuleError("Inventory location code already exists")
    return _create(db, model=InventoryLocation, tenant_id=tenant_id, actor=actor,
                   action="inventory_location.created", data=data)


def create_inventory_item(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    existing = db.scalar(select(InventoryItem).where(
        InventoryItem.tenant_id == tenant_id,
        InventoryItem.code == data["code"],
    ))
    if existing:
        raise SupportingModuleError("Inventory item code already exists")
    data["quantity_on_hand"] = Decimal("0")
    return _create(db, model=InventoryItem, tenant_id=tenant_id, actor=actor,
                   action="inventory_item.created", data=data)


def create_inventory_movement(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    item = db.get(InventoryItem, data["item_id"])
    if item is None or item.tenant_id != tenant_id:
        raise SupportingModuleError("Inventory item not found")
    if data["location_id"]:
        location = db.get(InventoryLocation, data["location_id"])
        if location is None or location.tenant_id != tenant_id:
            raise SupportingModuleError("Inventory location not found")
    quantity = Decimal(str(data["quantity"]))
    movement_type = data["movement_type"]
    if movement_type == StockMovementType.RECEIPT:
        item.quantity_on_hand = Decimal(str(item.quantity_on_hand)) + quantity
    elif movement_type == StockMovementType.RETURN:
        item.quantity_on_hand = Decimal(str(item.quantity_on_hand)) + quantity
    elif movement_type == StockMovementType.ADJUSTMENT:
        item.quantity_on_hand = quantity
    elif movement_type in {StockMovementType.ISSUE, StockMovementType.TRANSFER}:
        if quantity > Decimal(str(item.quantity_on_hand)):
            raise SupportingModuleError("Insufficient stock")
        item.quantity_on_hand = Decimal(str(item.quantity_on_hand)) - quantity
    movement = InventoryMovement(
        tenant_id=tenant_id,
        occurred_at=datetime.now(timezone.utc),
        **data,
    )
    db.add(movement)
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id, action="inventory_movement.created",
           target_type="inventory_movement", target_id=movement.id)
    db.commit()
    db.refresh(movement)
    return movement


def create_inventory_asset(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    item = db.get(InventoryItem, data["item_id"])
    if item is None or item.tenant_id != tenant_id:
        raise SupportingModuleError("Inventory item not found")
    existing = db.scalar(select(InventoryAsset).where(
        InventoryAsset.tenant_id == tenant_id,
        InventoryAsset.asset_tag == data["asset_tag"],
    ))
    if existing:
        raise SupportingModuleError("Asset tag already exists")
    return _create(db, model=InventoryAsset, tenant_id=tenant_id, actor=actor,
                   action="inventory_asset.created", data=data)


def create_purchase_request(db: Session, *, tenant_id: UUID, actor: SchoolUser, data: dict):
    item = db.get(InventoryItem, data["item_id"])
    if item is None or item.tenant_id != tenant_id:
        raise SupportingModuleError("Inventory item not found")
    return _create(db, model=PurchaseRequest, tenant_id=tenant_id, actor=actor,
                   action="inventory_purchase_request.created", data=data)


def review_purchase_request(db: Session, *, tenant_id: UUID, actor: SchoolUser,
                            request_id: UUID, status):
    request = db.get(PurchaseRequest, request_id)
    if request is None or request.tenant_id != tenant_id:
        raise SupportingModuleError("Purchase request not found")
    if request.status != PurchaseRequestStatus.PENDING:
        raise SupportingModuleError("Purchase request already reviewed")
    allowed = {
        PurchaseRequestStatus.PENDING: {
            PurchaseRequestStatus.APPROVED,
            PurchaseRequestStatus.REJECTED,
        },
        PurchaseRequestStatus.APPROVED: {PurchaseRequestStatus.ORDERED},
    }
    if status not in allowed.get(request.status, set()):
        raise SupportingModuleError("Invalid purchase request status")
    request.status = status
    db.flush()
    _audit(db, actor=actor, tenant_id=tenant_id,
           action="inventory_purchase_request.reviewed",
           target_type="inventory_purchase_request", target_id=request.id,
           metadata={"status": status.value})
    db.commit()
    db.refresh(request)
    return request


def list_purchase_requests(db: Session, *, tenant_id: UUID) -> list[PurchaseRequest]:
    return db.scalars(
        select(PurchaseRequest)
        .where(PurchaseRequest.tenant_id == tenant_id)
        .order_by(PurchaseRequest.created_at.desc())
    ).all()


def list_low_stock(db: Session, *, tenant_id: UUID):
    return db.scalars(
        select(InventoryItem).where(
            InventoryItem.tenant_id == tenant_id,
            InventoryItem.quantity_on_hand <= InventoryItem.minimum_stock,
        )
    ).all()
