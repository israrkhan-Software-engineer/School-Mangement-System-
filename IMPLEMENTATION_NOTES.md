# Implementation Notes

## 1. Baseline Status

- SRS version: 1.0.
- SRS status: Baseline Draft for Review and Approval.
- Existing project: no application code or configuration existed before implementation.
- Development status: backend implementation slices exist through Phase 9; full SRS traceability, UI workflows, integrations, testing, and production acceptance remain.
- The roadmap was approved before implementation began.

## 2. Mandatory Constraints

- Use only the finalized technology stack unless explicitly approved otherwise.
- Do not replace Next.js, FastAPI, or PostgreSQL.
- Do not create separate databases for individual schools.
- Begin with a modular monolith backend.
- Do not implement all modules at once.
- Do not add SRS-outside features.
- Do not resolve ambiguous business decisions through assumptions.
- Do not proceed to the next phase without the required approval and verification gate.

## 3. Architectural Decisions Already Established

- Multi-school SaaS with one tenant per school as the proposed baseline.
- Centralized backend and business rules for web, desktop, and mobile.
- Modular monolith before considering microservices.
- PostgreSQL, SQLAlchemy, and Alembic.
- FastAPI REST APIs with OpenAPI.
- Next.js web application.
- Electron desktop application.
- React Native/Expo mobile application.
- Redis, Celery, S3-compatible storage, Docker, and Nginx.

### Implemented foundation details

- FastAPI modular package structure under `backend/app`.
- PostgreSQL SQLAlchemy session and Alembic migration environment.
- Platform authentication with Argon2 and signed JWT access tokens.
- TOTP MFA setup and verification.
- Tenant registration, review, approval/rejection/corrections, and lifecycle transitions.
- Audit event persistence for tenant actions.
- Docker configuration for API and PostgreSQL.
- Focused API tests using an isolated SQLite test database.
- Revocable platform sessions and login history.
- Authentication/reset throttling.
- Single-use password reset tokens with SMTP delivery.
- Reset revocation of active platform sessions.
- School identity, RBAC, role switching, and permission enforcement.
- School login history and single-use password recovery.
- Tenant-aware RBAC foreign keys and PostgreSQL RLS.
- Time-limited support-access grants and audit.
- School profile/settings and academic year/term configuration.
- Active-year and active-term constraints.
- Phase 2 audit events and RLS policies.
- Classes, sections, subjects, classrooms, students, guardians, enrollments, staff, notices, calendar, teacher assignments, and timetable.
- Teacher attendance, corrections, assignments, resources, and marks workflows.
- Student dashboard, submissions, profile changes, and read-only result/fee/transport/library views.
- Parent verified-child dashboard and portal views.
- Academic progress, result, fee, transport, and library integration contracts.
- Admission enquiry, application, document, assessment, decision, offer, and enrollment conversion.
- Duplicate applicant warning and tenant-unique application/offer numbering.
- Accepted-offer conversion to student, guardian, and enrollment records.
- Fee heads, plans, student assignments, invoices, payments, receipts, concessions, refunds, expenses, reconciliation, period closing, and summary reports.
- Precision-safe Numeric money storage and balance updates.
- Fee-plan approval, grace/late-fee rules, operational validations, read APIs, and date-filtered reports.
- Concession/refund state guards and cumulative refund limits.
- Expense approval and financial-period overlap validation.
- Exam setup, schedules, grading, marks, result calculation, report cards, publication, and rechecking.
- Marks-window enforcement and approval-before-publication separation.
- Employee lifecycle, contracts/documents, leave, attendance, salary components, payroll, payslips, and HR reports.
- Leave balance and annual-limit enforcement.
- Approved payroll and restricted payslip handling.
- Transport routes, stops, vehicle capacity, and student assignment.
- Library catalog, copy availability, issue/return, reservations, and fines.
- Inventory quantities, movements, assets, purchase requests, and low-stock checks.
- Health/readiness, request IDs, Redis/Celery foundations, notification outbox, push devices, private uploads, async jobs, and backup/runbook assets.

## 4. SRS Clarifications and Open Issues

- The SRS says the technology stack is finalized in the project instructions, while the SRS itself says final technology choices must be selected in an SDS. The project instructions override for this project.
- The SRS is a draft and requires stakeholder review and approval.
- Tenant/campus structure is open.
- Subscription policy is open.
- Payment providers and supported workflows are open.
- Currency/language launch scope is open.
- Mobile delivery strategy and one-app-versus-role-app behavior are open.
- Offline scope is open.
- Attendance device requirements are open.
- Retention periods are open.
- Service targets require approval.
- Approval thresholds and approver roles are open.

## 5. Known Limitations

- Detailed tenant-owned schemas and RLS policies exist through Phase 9; mobile release and final production acceptance remain.
- The repository includes backend, Next.js web, Expo mobile, and Electron desktop foundations.
- Focused foundation tests exist; broader test and CI/CD coverage do not.
- Production deployment configuration is present for Docker, Redis, Celery, Nginx, and PostgreSQL, but external secrets/TLS are release inputs.
- No final production targets or legal/regulatory retention policy exists.
- Payment, SMS, email, push, and storage adapters are configured as replaceable interfaces; live provider credentials and accounts remain release inputs.
- Mobile OS support and app-store publication require final stakeholder/provider approval.
- Phase 1 identity and isolation are implemented; production provider monitoring and distributed throttling remain.
- MFA setup exists, but production MFA enforcement and recovery procedures require completion.
- Foundation tests use SQLite; PostgreSQL-specific migration and RLS behavior require separate validation.
- SMTP delivery is configured through environment variables and requires a production email provider/credentials.
- The current authentication throttling is process-local; distributed Redis throttling remains a production hardening item.
- School and platform password reset delivery requires a configured production SMTP provider.
- Phase 8 transport, library, and inventory backend code exists; complete end-user workflows and phase-specific tests remain.
- `SRS_TRACEABILITY.md` records the initial requirement-by-requirement status and open decisions. Its statuses are audit findings, not stakeholder acceptance.

## 6. Future Notes

Add decisions here only after they are approved. Each note should record:

- Decision.
- Rationale.
- Affected SRS requirements.
- Security/data impact.
- Implementation impact.
- Approval date and owner.

