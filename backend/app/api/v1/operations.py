from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_school_user, require_permission
from app.models.operations import PushDevice
from app.models.school_identity import (
    SchoolPermission,
    SchoolRole,
    SchoolRolePermission,
)
from app.models.tenant import Tenant
from app.models.superadmin import SubscriptionPlan, TenantSubscription
from app.schemas.operations import (
    AsyncJobCreate,
    NotificationCreate,
    PushDeviceCreate,
)
from app.services.operations import (
    OperationsError,
    create_async_job,
    list_async_jobs,
    queue_notification,
)
from app.services.storage import StorageError, save_document, validate_file_magic


router = APIRouter(tags=["operations"])


@router.get("/mobile/home")
def mobile_home(
    context=Depends(get_current_school_user),
    db: Session = Depends(get_db),
):
    user, tenant_id, role_id = context
    tenant = db.get(Tenant, tenant_id)
    role = db.get(SchoolRole, role_id)
    permission_codes = db.scalars(
        select(SchoolPermission.code)
        .join(
            SchoolRolePermission,
            SchoolRolePermission.permission_id == SchoolPermission.id,
        )
        .where(
            SchoolRolePermission.tenant_id == tenant_id,
            SchoolRolePermission.role_id == role_id,
        )
        .order_by(SchoolPermission.code)
    ).all()
    return {
        "tenant_id": str(tenant_id),
        "role_id": str(role_id),
        "user_id": str(user.id),
        "full_name": user.full_name,
        "email": user.email,
        "school_name": tenant.name if tenant else "School",
        "role_code": role.code if role else "school_user",
        "role_name": role.name if role else "School User",
        "permissions": permission_codes,
        "features": ["dashboard", "profile", "notifications"],
    }


@router.post("/school/push-devices")
def register_push_device(
    payload: PushDeviceCreate,
    context=Depends(get_current_school_user),
    db: Session = Depends(get_db),
):
    user, tenant_id, _ = context
    existing = db.scalar(
        select(PushDevice).where(
            PushDevice.tenant_id == tenant_id,
            PushDevice.school_user_id == user.id,
            PushDevice.platform == payload.platform,
            PushDevice.device_token == payload.device_token,
        )
    )
    if existing:
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return existing
    device = PushDevice(
        tenant_id=tenant_id,
        school_user_id=user.id,
        platform=payload.platform,
        device_token=payload.device_token,
        is_active=True,
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@router.post("/notifications")
def notification(
    payload: NotificationCreate,
    context=Depends(require_permission("school.notices.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    try:
        item = queue_notification(
            db,
            tenant_id=tenant_id,
            recipient_user_id=payload.recipient_user_id,
            channel=payload.channel,
            template_code=payload.template_code,
            payload=payload.payload,
        )
        return jsonable_encoder(item)
    except OperationsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/jobs")
def async_job(
    payload: AsyncJobCreate,
    context=Depends(require_permission("school.data_jobs.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    item = create_async_job(
        db,
        tenant_id=tenant_id,
        job_type=payload.job_type,
        parameters=payload.parameters,
    )
    return jsonable_encoder(item)


@router.get("/jobs")
def async_jobs(
    context=Depends(require_permission("school.data_jobs.manage")),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    return jsonable_encoder(list_async_jobs(db, tenant_id=tenant_id))


@router.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    context=Depends(get_current_school_user),
    db: Session = Depends(get_db),
):
    _, tenant_id, _ = context
    content = bytearray()
    head = b""
    while True:
        chunk = file.file.read(64 * 1024)
        if not chunk:
            break
        if len(content) + len(chunk) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File exceeds 10 MB")
        if not head:
            head = chunk[:16]
        content.extend(chunk)
    subscription = db.scalar(
        select(TenantSubscription).where(TenantSubscription.tenant_id == tenant_id)
    )
    if subscription is not None:
        plan = db.get(SubscriptionPlan, subscription.plan_id)
        if plan is not None and plan.storage_limit_mb > 0:
            max_bytes = plan.storage_limit_mb * 1024 * 1024
            if len(content) > max_bytes:
                raise HTTPException(status_code=413, detail="Tenant storage limit exceeded")
    try:
        validate_file_magic(file.filename or "document", head)
    except StorageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        storage_key = save_document(
            tenant_id=str(tenant_id),
            filename=file.filename or "document",
            content=bytes(content),
            allowed_extensions={".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xlsx"},
        )
        return {"storage_key": storage_key}
    except StorageError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
