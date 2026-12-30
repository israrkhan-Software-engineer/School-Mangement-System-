from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_super_admin, require_support_access
from app.models.platform import PlatformUser
from app.schemas.support_access import (
    SupportAccessCreate,
    SupportAccessRead,
    SupportAccessRevoke,
)
from app.services.support_access import (
    SupportAccessError,
    create_support_access,
    list_support_access,
    revoke_support_access,
)


router = APIRouter(prefix="/platform/support-access", tags=["support-access"])


@router.post("/{tenant_id}", response_model=SupportAccessRead)
def grant(
    tenant_id: UUID,
    payload: SupportAccessCreate,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    return create_support_access(
        db,
        tenant_id=tenant_id,
        actor=actor,
        reason=payload.reason,
        expires_in_minutes=payload.expires_in_minutes,
    )


@router.get("/{tenant_id}", response_model=list[SupportAccessRead])
def list_grants(
    tenant_id: UUID,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    return list_support_access(db, tenant_id=tenant_id, actor=actor)


@router.delete("/{tenant_id}/{grant_id}", response_model=SupportAccessRead)
def revoke(
    tenant_id: UUID,
    grant_id: UUID,
    payload: SupportAccessRevoke,
    db: Session = Depends(get_db),
    actor: PlatformUser = Depends(require_super_admin),
):
    try:
        return revoke_support_access(
            db,
            tenant_id=tenant_id,
            grant_id=grant_id,
            actor=actor,
            reason=payload.reason,
        )
    except SupportAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/{tenant_id}/check")
def check(
    tenant_id: UUID,
    _: PlatformUser = Depends(require_support_access),
):
    return {"tenant_id": str(tenant_id), "support_access": "active"}
