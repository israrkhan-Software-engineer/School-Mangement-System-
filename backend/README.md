# SMS Backend

## Local setup

1. Copy `.env.example` to `.env`.
2. Replace all placeholder secrets and database credentials.
3. Install: `python -m pip install -e ".[test]"`.
4. Run migrations: `alembic upgrade head`.
5. Create a Super Admin: `python scripts/create_super_admin.py --email ... --password ... --full-name ...`.
6. Start: `uvicorn app.main:app --reload`.

The initial platform API exposes tenant application review and lifecycle operations. Production Super Admin accounts must complete MFA setup before privileged use.

## Local demo data

With the backend running against the development SQLite database, run
`python scripts/seed_demo_school.py` from the `backend` directory. The script
adds synthetic records to the isolated `demo-school` tenant and prints a
generated school-admin login. It refuses to modify a demo tenant that already
contains business records. Finance examples use `XXX` as a non-currency
placeholder.

Password reset requires a configured SMTP host and sender. Reset links expire after the configured interval and are single-use. A successful reset revokes all active platform sessions.

## Phase 9 operations

- `GET /health/live` and `GET /health/ready` provide liveness/readiness checks.
- `GET /api/v1/mobile/home` provides a role-neutral mobile home context.
- `POST /api/v1/school/push-devices` registers a push device.
- `POST /api/v1/notifications` queues a notification.
- `POST /api/v1/jobs` queues an import/export job.
- `POST /api/v1/documents/upload` validates and stores a private document.

