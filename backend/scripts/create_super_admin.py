import argparse
from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models.platform import PlatformUser, PlatformUserRole, PlatformUserStatus
from app.security.passwords import hash_password


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--full-name", required=True)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        existing = db.scalar(
            select(PlatformUser).where(PlatformUser.email == args.email.lower())
        )
        if existing:
            raise SystemExit("A platform user with this email already exists")
        user = PlatformUser(
            email=args.email.lower(),
            full_name=args.full_name,
            password_hash=hash_password(args.password),
            role=PlatformUserRole.SUPER_ADMIN,
            status=PlatformUserStatus.ACTIVE,
            mfa_enabled=False,
            email_verified_at=datetime.now(timezone.utc),
        )
        db.add(user)
        db.commit()
        print(f"Created Super Admin {user.email}")
        print("Use the platform MFA setup endpoint before production login.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

