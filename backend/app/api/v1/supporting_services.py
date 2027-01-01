from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_permission
from app.schemas.supporting_services import (
    DriverCreate,
    InventoryAssetCreate,
    InventoryItemCreate,
    InventoryLocationCreate,
    InventoryMovementCreate,
    LibraryBookCreate,
    LibraryCopyCreate,
    LibraryLoanCreate,
    LibraryReservationCreate,
    LibraryCategoryCreate,
    LibraryReturn,
    PurchaseRequestCreate,
    PurchaseRequestReview,
    RouteCreate,
    StopCreate,
    TransportAssignmentCreate,
    VehicleCreate,
)
from app.services.supporting_services import (
    SupportingModuleError,
    assign_transport,
    create_driver,
    create_inventory_asset,
    create_inventory_item,
    create_inventory_location,
    create_inventory_movement,
    create_library_book,
    create_library_category,
    create_library_copy,
    create_library_reservation,
    create_purchase_request,
    create_route,
    create_stop,
    create_vehicle,
    issue_library_loan,
    list_inventory_items,
    list_library_books,
    list_library_categories,
    list_library_loans,
    list_low_stock,
    list_purchase_requests,
    list_drivers,
    list_routes,
    list_vehicles,
    review_purchase_request,
    return_library_loan,
)


router = APIRouter(prefix="/support", tags=["supporting-modules"])


def _error(exc: SupportingModuleError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


def _call(service, *, context, db, **kwargs):
    actor, tenant_id, _ = context
    try:
        return jsonable_encoder(
            service(db, tenant_id=tenant_id, actor=actor, **kwargs)
        )
    except SupportingModuleError as exc:
        raise _error(exc) from exc


@router.post("/transport/vehicles", status_code=status.HTTP_201_CREATED)
def transport_vehicle(
    payload: VehicleCreate,
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_vehicle, context=context, db=db, data=payload.model_dump())


@router.get("/transport/vehicles")
def transport_vehicles(
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_vehicles(db, tenant_id=tenant_id))


@router.get("/transport/drivers")
def transport_drivers(
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_drivers(db, tenant_id=tenant_id))


@router.post("/transport/drivers", status_code=status.HTTP_201_CREATED)
def transport_driver(
    payload: DriverCreate,
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_driver, context=context, db=db, data=payload.model_dump())


@router.post("/transport/routes", status_code=status.HTTP_201_CREATED)
def transport_route(
    payload: RouteCreate,
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_route, context=context, db=db, data=payload.model_dump())


@router.get("/transport/routes")
def transport_routes(
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_routes(db, tenant_id=tenant_id))


@router.post("/transport/routes/{route_id}/stops", status_code=status.HTTP_201_CREATED)
def transport_stop(
    route_id: UUID,
    payload: StopCreate,
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_stop,
        context=context,
        db=db,
        route_id=route_id,
        data=payload.model_dump(),
    )


@router.post("/transport/assignments", status_code=status.HTTP_201_CREATED)
def transport_assignment(
    payload: TransportAssignmentCreate,
    context=Depends(require_permission("transport.manage")),
    db: Session = Depends(get_db),
):
    return _call(assign_transport, context=context, db=db, data=payload.model_dump())


@router.post("/library/categories", status_code=status.HTTP_201_CREATED)
def library_category(
    payload: LibraryCategoryCreate,
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_library_category,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.get("/library/categories")
def library_categories(
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_library_categories(db, tenant_id=tenant_id))


@router.post("/library/books", status_code=status.HTTP_201_CREATED)
def library_book(
    payload: LibraryBookCreate,
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_library_book, context=context, db=db, data=payload.model_dump())


@router.get("/library/books")
def library_books(
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_library_books(db, tenant_id=tenant_id))


@router.get("/library/loans")
def library_loans(
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_library_loans(db, tenant_id=tenant_id))


@router.post("/library/books/{book_id}/copies", status_code=status.HTTP_201_CREATED)
def library_copy(
    book_id: UUID,
    payload: LibraryCopyCreate,
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_library_copy,
        context=context,
        db=db,
        book_id=book_id,
        data=payload.model_dump(),
    )


@router.post("/library/loans", status_code=status.HTTP_201_CREATED)
def library_loan(
    payload: LibraryLoanCreate,
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    return _call(issue_library_loan, context=context, db=db, data=payload.model_dump())


@router.post("/library/loans/{loan_id}/return")
def library_return(
    loan_id: UUID,
    payload: LibraryReturn,
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        return_library_loan,
        context=context,
        db=db,
        loan_id=loan_id,
        fine_amount=payload.fine_amount,
    )


@router.post("/library/reservations", status_code=status.HTTP_201_CREATED)
def library_reservation(
    payload: LibraryReservationCreate,
    context=Depends(require_permission("library.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_library_reservation,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/inventory/locations", status_code=status.HTTP_201_CREATED)
def inventory_location(
    payload: InventoryLocationCreate,
    context=Depends(require_permission("inventory.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_inventory_location,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/inventory/items", status_code=status.HTTP_201_CREATED)
def inventory_item(
    payload: InventoryItemCreate,
    context=Depends(require_permission("inventory.manage")),
    db: Session = Depends(get_db),
):
    data = payload.model_dump()
    data["minimum_stock"] = data["minimum_stock"]
    return _call(create_inventory_item, context=context, db=db, data=data)


@router.get("/inventory/items")
def inventory_items(
    context=Depends(require_permission("inventory.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_inventory_items(db, tenant_id=tenant_id))


@router.post("/inventory/movements", status_code=status.HTTP_201_CREATED)
def inventory_movement(
    payload: InventoryMovementCreate,
    context=Depends(require_permission("inventory.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_inventory_movement,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/inventory/assets", status_code=status.HTTP_201_CREATED)
def inventory_asset(
    payload: InventoryAssetCreate,
    context=Depends(require_permission("inventory.manage")),
    db: Session = Depends(get_db),
):
    return _call(create_inventory_asset, context=context, db=db, data=payload.model_dump())


@router.post("/inventory/purchase-requests", status_code=status.HTTP_201_CREATED)
def purchase_request(
    payload: PurchaseRequestCreate,
    context=Depends(require_permission("inventory.purchase_requests.manage")),
    db: Session = Depends(get_db),
):
    return _call(
        create_purchase_request,
        context=context,
        db=db,
        data=payload.model_dump(),
    )


@router.post("/inventory/purchase-requests/{request_id}/review")
def purchase_request_review(
    request_id: UUID,
    payload: PurchaseRequestReview,
    context=Depends(require_permission("inventory.purchase_requests.approve")),
    db: Session = Depends(get_db),
):
    return _call(
        review_purchase_request,
        context=context,
        db=db,
        request_id=request_id,
        status=payload.status,
    )


@router.get("/inventory/purchase-requests")
def purchase_requests(
    context=Depends(require_permission("inventory.purchase_requests.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_purchase_requests(db, tenant_id=tenant_id))


@router.get("/inventory/low-stock")
def inventory_low_stock(
    context=Depends(require_permission("inventory.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_low_stock(db, tenant_id=tenant_id))
