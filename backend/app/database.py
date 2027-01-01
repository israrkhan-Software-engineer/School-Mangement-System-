from collections.abc import Generator
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy import event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@event.listens_for(Session, "after_begin")
def restore_rls_context(session: Session, transaction, connection) -> None:
    if connection.dialect.name != "postgresql":
        return
    tenant_id = session.info.get("tenant_id")
    bypass_rls = session.info.get("bypass_rls", False)
    connection.execute(
        text(
            "SELECT set_config('app.bypass_rls', :bypass_rls, true), "
            "set_config('app.tenant_id', :tenant_id, true)"
        ),
        {
            "bypass_rls": "on" if bypass_rls else "off",
            "tenant_id": str(tenant_id) if tenant_id else "",
        },
    )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def set_tenant_context(db: Session, tenant_id: UUID) -> None:
    db.info["tenant_id"] = tenant_id
    db.info["bypass_rls"] = False
    if db.bind and db.bind.dialect.name == "postgresql":
        db.execute(
            text(
                "SELECT set_config('app.tenant_id', :tenant_id, true), "
                "set_config('app.bypass_rls', 'off', true)"
            ),
            {"tenant_id": str(tenant_id)},
        )


def set_platform_context(db: Session) -> None:
    db.info["tenant_id"] = None
    db.info["bypass_rls"] = True
    if db.bind and db.bind.dialect.name == "postgresql":
        db.execute(
            text(
                "SELECT set_config('app.bypass_rls', 'on', true), "
                "set_config('app.tenant_id', '', true)"
            )
        )

