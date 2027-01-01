# Architecture Baseline

## 1. Purpose

This document records the target architecture derived from the SRS and the finalized technology stack. It is a baseline for detailed design, not an implementation authorization.

## 2. Target Architecture

### Backend

- Python and FastAPI.
- Modular monolith, not microservices.
- REST APIs and Swagger/OpenAPI.
- Separate routers, services, models, schemas, and repositories where appropriate.
- Business logic outside route handlers.
- SQLAlchemy ORM and Alembic migrations.
- PostgreSQL as the shared database.
- Redis for caching and temporary data.
- Celery for background jobs.
- S3-compatible storage for private documents and uploads.
- Nginx for production routing/proxying.
- Docker for repeatable environments.

### Web frontend

- Next.js.
- React.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.
- Separate role-specific portal experiences and navigation.
- Backend permissions remain authoritative.

### Desktop

- Electron.
- Uses centralized backend APIs and business rules.
- Desktop-specific behavior only where platform requirements demand it.

### Mobile

- React Native and Expo.
- Uses centralized backend APIs and business rules.
- Mobile-specific navigation and interaction patterns.

## 3. Tenant and Authorization Architecture

- Trusted authenticated tenant context.
- Tenant identity derived from authentication/session, not blindly accepted client input.
- RBAC and permission checks on every protected operation.
- School users limited to assigned tenant, portal, role, class, subject, and module permissions.
- Super Admin separated from school-level authentication and protected with stronger controls.
- Multi-role users switch only among explicitly authorized roles and schools.
- Server-side enforcement for APIs, background jobs, files, exports, and reports.
- RLS considered where appropriate for defense in depth.

## 4. Shared Backend Services

The initial modular monolith should include shared capabilities for:

- Authentication and session management.
- Tenant context.
- RBAC and permission evaluation.
- Audit logging.
- Notification dispatch and delivery status.
- Private file storage and authorization.
- Import/export jobs.
- Reporting data access.
- Configuration and feature entitlements.
- Background job scheduling and execution.

### Initial implementation

The backend foundation currently implements:

- FastAPI application and versioned `/api/v1` routing.
- SQLAlchemy session management.
- Alembic migration environment.
- Platform authentication using Argon2 password hashing and signed JWT access tokens.
- TOTP MFA setup and verification for Super Admin accounts.
- Tenant registration review and lifecycle transitions.
- Audit event persistence for tenant application and lifecycle actions.
- Super Admin authorization dependency.
- Docker and PostgreSQL development configuration.
- Revocable platform sessions tied to JWT identifiers.
- Login-history persistence and authentication throttling.
- Single-use, expiring password reset tokens with SMTP delivery.
- Password reset revocation of active platform sessions.
- School authentication using tenant-derived JWT context.
- School role switching and permission enforcement.
- Tenant-aware RBAC relationships and PostgreSQL RLS.
- Time-limited support-access grants and audit.
- School login history and single-use password recovery.
- School profile/settings and academic year/term APIs.
- Class, section, subject, classroom, student, guardian, enrollment, staff, notice, calendar, teacher assignment, and timetable APIs.
- Tenant-aware Phase 2 relationships and PostgreSQL RLS.
- Phase 2 audit events for business-record creation.
- Tenant-scoped school profile and settings APIs.
- Tenant-scoped academic year and term APIs.
- Active academic-year and active-term business/database constraints.
- Audit events for Phase 2 configuration changes.
- Teacher dashboard, roster, attendance, assignment, resource, and marks APIs.
- Student dashboard, profile, timetable, attendance, assignments, resources, results, fee, transport, library, and profile-change APIs.
- Parent dashboard, verified-child access, attendance, results, assignments, timetable, fee, transport, library, and notice APIs.
- Read-only Phase 3 integration contracts for later examination, finance, transport, and library modules.
- Tenant-aware portal account links and PostgreSQL RLS for all Phase 3 tables.
- Admission enquiry, application, document, assessment, decision, offer, and conversion APIs.
- Admission workflow state transitions and accepted-offer conversion.
- Tenant-aware admission relationships and PostgreSQL RLS.
- Admission audit events for creation, status changes, decisions, offers, and conversion.
- Fee head, plan, assignment, invoice, payment, receipt, concession, refund, expense, reconciliation, period, and report APIs.
- Precision-safe financial calculations and auditable balance updates.
- Tenant-aware finance relationships and PostgreSQL RLS.
- Phase 5 permission checks and audit events.
- Fee-plan approval, late-fee application, expense approval, finance read APIs, and date-filtered reporting.
- Financial period overlap and academic-year validation.
- Concession/refund state guards and cumulative refund limits.
- Exam setup, schedules, grading, marks, results, report cards, publication, and recheck APIs.
- Marks windows, approval separation, and unpublished-result visibility controls.
- HR departments, designations, contracts, documents, leave, attendance, payroll, payslip, and report APIs.
- Tenant-aware HR relationships and PostgreSQL RLS.
- Leave-balance validation and approved payroll/payslip separation.
- Transport vehicle, driver, route, stop, and student-assignment APIs.
- Library catalog, copy, issue/return, reservation, and fine APIs.
- Inventory location, item, movement, asset, purchase-request, and low-stock APIs.
- Tenant-aware supporting-module relationships and PostgreSQL RLS.
- Request-ID propagation and database readiness endpoints.
- Redis/Celery production-hardening dependencies.
- Notification outbox, push-device, private upload, and async-job APIs.
- Local private storage with S3-compatible configuration hooks.
- Nginx and Docker worker support.
- Next.js web application shell and Electron desktop shell.
- Expo mobile application shell with secure token storage.

Backend implementation slices exist across Phases 1 through 9. This does not mean the complete SRS is implemented or accepted: web/mobile workflows, provider integrations, automated verification, and production readiness remain incomplete. See `SRS_TRACEABILITY.md`.

## 5. API and Integration Architecture

- Versioned REST endpoints with OpenAPI documentation.
- Explicit request/response schemas and validation.
- Standardized error handling.
- Replaceable adapters for payment, email, SMS, push, and object storage.
- Server-to-server callback validation for payment providers.
- Private file download through authorized APIs.
- External credentials stored in protected configuration/secrets management.

## 6. Frontend Architecture

- Shared design system and reusable components.
- Role-specific route guards and navigation.
- Backend permission checks remain mandatory.
- Common loading, success, empty, error, and validation states.
- Responsive web layouts for desktop, tablet, and mobile browsers.
- Accessible forms, lists, navigation, labels, and contrast.
- API integration through typed clients and standardized error handling.

## 7. Operations and Observability

- Centralized application logs.
- Error monitoring.
- Health checks.
- Operational alerts.
- Automated database backups and restore verification.
- Deployment procedures and runbooks.
- Environment variables for secrets and configuration.
- No secrets in source code.

## 8. Detailed Design Required Before Implementation

- Repository and package structure.
- API route and module boundaries.
- Database context and RLS approach.
- Authentication/token/session design.
- Permission model and role-switch behavior.
- Audit event schema and retention.
- Notification provider adapters.
- File storage and authorization model.
- Background job conventions.
- Frontend route/layout conventions.
- Test and CI/CD strategy.
- Deployment topology and environment management.

### Current implementation boundary

Backend routes, models, and services exist for the listed module families through Phase 9. The current web/mobile applications are partial client shells with selected workflows, and module-level SRS acceptance tests and production integrations remain incomplete. See `SRS_TRACEABILITY.md` for the initial requirement mapping.

## Phase 5 deployment foundations

- API and worker database traffic can be pooled through PgBouncer in Docker deployments.
- Redis cache access is optional and fail-open for read-heavy, low-risk views.
- Docker services include restart policies and health checks for database, Redis, API and Nginx.
- Production high availability requires multiple API replicas, managed PostgreSQL/Redis, shared object storage and centralized observability.
- OpenAPI export and typed API client foundations align web/mobile contract usage.
- CI includes Python and frontend tests, SAST, dependency/SCA scanning and baseline DAST.
- Expo/EAS release profiles are prepared, but credentials and store publication remain external approval tasks.

