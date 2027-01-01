from fastapi import APIRouter

from app.api.v1 import (
    platform_auth,
    superadmin,
    operations,
    supporting_services,
    human_resources,
    examinations,
    finance,
    admissions,
    portals,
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
api_router.include_router(portals.router)
api_router.include_router(admissions.router)
api_router.include_router(finance.router)
api_router.include_router(examinations.router)
api_router.include_router(human_resources.router)
api_router.include_router(supporting_services.router)
api_router.include_router(operations.router)

