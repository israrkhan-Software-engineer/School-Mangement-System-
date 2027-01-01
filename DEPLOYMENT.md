# Deployment and Operations

## Prerequisites

- PostgreSQL 16 or managed PostgreSQL
- Redis 7
- Docker and Docker Compose
- TLS certificates
- SMTP or another verified email provider
- Optional S3-compatible object storage
- Optional Firebase/FCM credentials
- Expo account and signing credentials for mobile releases

## Local production-style startup

Create a secrets environment containing at least:

- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `SMS_JWT_SECRET`
- `SMS_MFA_ENCRYPTION_KEY`

Then run:

```sh
docker compose --env-file backend/.env.example -f backend/docker-compose.yml up -d
```

The Compose file routes API and worker database connections through PgBouncer. PostgreSQL, Redis, the API, the worker, and Nginx have restart policies and health checks.

## Multi-node deployment

Docker Compose is suitable for a single host or controlled staging topology. Production high availability requires:

- managed PostgreSQL with replicas and backup/restore automation
- PgBouncer or managed pooling in front of PostgreSQL
- Redis HA or managed Redis
- two or more stateless API replicas behind a load balancer
- multiple Celery workers
- shared S3-compatible private storage
- centralized logs, metrics, tracing, and alerting

TLS termination can remain in Nginx or move to a managed load balancer.

## Health and recovery

- Liveness: `GET /health/live`
- Readiness: `GET /health/ready`
- Readiness requires database access and Redis when Redis rate limiting is enabled.
- Restore only from a verified backup into an isolated database first.
- Roll out migrations before application replicas.

## Mobile releases

Android/iOS builds are manual release-preparation workflows. Configure `EXPO_TOKEN` and platform signing credentials only in protected CI secrets or the approved EAS account.

The repository includes:

- `mobile/eas.json`
- `mobile/package.json` build and submit scripts
- `.github/workflows/mobile-release.yml`

No store submission should be performed without owner approval.
