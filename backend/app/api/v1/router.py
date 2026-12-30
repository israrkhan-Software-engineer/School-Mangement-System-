from fastapi import APIRouter

from app.api.v1 import (
    platform_auth,
    superadmin,
    phase9_operations,
    phase8_supporting,
    phase7_hr,
    phase6_examination,
    phase5_finance,
    phase4_admission,
    phase3_portals,
    school_admin,
    school_academic,
    school_auth,
    school_configuration,
    support_access,
    tenants,
)


api_router = APIRouter(prefix="/api/v1")
api_router.include_router(platform_auth.router)
api_router.include_router(superadmin.router)
api_router.include_router(tenants.router)
api_router.include_router(school_auth.router)
api_router.include_router(school_admin.router)
api_router.include_router(school_configuration.router)
api_router.include_router(school_academic.router)
api_router.include_router(support_access.router)
api_router.include_router(phase3_portals.router)
api_router.include_router(phase4_admission.router)
api_router.include_router(phase5_finance.router)
api_router.include_router(phase6_examination.router)
api_router.include_router(phase7_hr.router)
api_router.include_router(phase8_supporting.router)
api_router.include_router(phase9_operations.router)

