# Production Runbook

## Health

- Liveness: `GET /health/live`
- Readiness: `GET /health/ready`
- API documentation: `/docs`

## Database

1. Use Alembic migrations before starting the API.
2. Run `scripts/backup_postgres.sh` for a logical PostgreSQL backup.
3. Restore and verify the backup into an isolated database using `scripts/verify_restore.sh`.
4. Never restore directly into the production database without a maintenance window and validation.

## Redis and workers

- Start Redis with the API and Celery worker.
- Set `SMS_REDIS_URL` consistently for API and workers.
- Set `SMS_RATE_LIMIT_BACKEND=redis` for distributed throttling.

## Secrets

- Set `SMS_JWT_SECRET` to a high-entropy secret.
- Set SMTP, push, and object-storage credentials only through protected environment/secrets configuration.
- Never place credentials in source files or API responses.

## Storage

- Production private documents should use the S3-compatible adapter.
- Use private buckets and short-lived signed downloads or authorized download APIs.
- Validate file type and size before storage.
