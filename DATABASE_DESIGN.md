# Database Design Baseline

## 1. Purpose

This document records the conceptual database requirements from the SRS. It is not a final schema and does not authorize migrations.

## 2. Database Technology

- PostgreSQL.
- SQLAlchemy ORM.
- Alembic migrations.
- Precision-safe numeric or integer-minor-unit representation for money.
- No floating-point arithmetic for monetary values.

## 3. Tenant Isolation Strategy

Every tenant-owned record must belong to exactly one tenant. Tenant identity is derived from trusted authenticated context and is never trusted solely from client input.

### Required controls

- Tenant key on every tenant-owned table.
- Foreign keys and tenant-aware uniqueness constraints.
- Repository/service queries that always include tenant scope.
- PostgreSQL Row-Level Security (RLS) where appropriate.
- Tenant context propagated to background jobs, exports, imports, file access, and reports.
- Automated tests proving cross-tenant read/write denial.
- Super Admin platform operations separated from ordinary school tenant access.
- Exceptional support access requires authorization, time limits, and audit.

## 4. Core Data Domains

### Platform and tenant

- Tenant
- Subscription
- Plan
- Tenant settings
- Platform user
- Support access record

### Initial foundation migration

The first migration creates:

- `platform_users`: platform identity, role, status, password hash, and MFA state.
- `tenant_applications`: registration request, review state, reason, reviewer, and timestamps.
- `tenants`: immutable application link, unique slug, lifecycle status, and lifecycle reasons.
- `audit_events`: actor, tenant, action, outcome, target, source, metadata, and timestamps.
- `platform_sessions`: platform user, JWT identifier, expiry, revocation, and timestamps.
- `platform_login_history`: actor lookup, email, outcome, reason, IP, user agent, MFA requirement, and timestamps.
- `platform_password_reset_tokens`: user, hashed token, expiry, use timestamp, and timestamps.
- `school_users`, `school_roles`, `school_permissions`, `school_role_permissions`, `school_user_roles`, and `school_sessions`: tenant-owned school identity/RBAC records.
- `support_access_grants`: time-limited, audited platform support access.
- `school_login_history`: tenant-scoped school login outcomes and security metadata.
- `school_password_reset_tokens`: tenant-scoped, hashed, single-use school reset tokens.
- `school_classes`, `school_sections`, `school_subjects`, `classrooms`: academic structure and classroom capacity.
- `students`, `guardians`, `guardian_student_links`, `student_enrollments`: student and guardian master data and enrollment.
- `staff`: tenant-scoped employee master records.
- `notices`, `calendar_events`: school communication and calendar records.
- `teacher_assignments`, `timetable_entries`: teacher allocations and timetable schedules.
- `school_profiles`: one tenant-scoped school profile with profile, contact, timezone, and currency fields.
- `school_settings`: tenant-scoped key/value settings with tenant/key uniqueness.
- `academic_years`: tenant-scoped academic year, dates, code, name, and lifecycle status.
- `academic_terms`: tenant-scoped terms linked to a tenant-matching academic year, dates, code, name, and status.
- `admission_enquiries`: prospective applicant and guardian enquiry records.
- `admission_applications`: application number, applicant/guardian data, form data, status, duplicate warning, and academic target.
- `admission_documents`: application document checklist, storage reference, and verification state.
- `admission_assessments`: assessment schedule, result data, and completion/cancellation state.
- `admission_decisions`: offer/reject/waitlist decision and actor/timestamp.
- `admission_offers`: offer number, terms, expiry, acceptance, and decline state.
- `admission_enrollment_conversions`: application-to-student/enrollment conversion audit.
- `fee_heads`, `fee_plans`, `fee_plan_items`: tenant-scoped fee configuration.
- `student_fee_assignments`: student-to-plan assignment for an academic year.
- `invoices`, `invoice_lines`: uniquely numbered invoices and fee-head lines.
- `payments`, `receipts`: payment records and tenant-unique receipt identifiers.
- `concessions`, `refunds`: approval-controlled financial adjustments.
- `expenses`, `reconciliations`, `financial_periods`: expense, external matching, and period-close records.
- `fee_plans` includes grace-period days and configured late-fee amount.
- `invoices` includes copied grace-period rules, configured late-fee amount, and applied-at timestamp.
- `financial_periods` includes close reason and closed actor/timestamp.
- `exam_sessions`, `exam_subjects`, `exam_schedules`: exam setup and subject/class scheduling.
- `grading_rules`: configurable grade/grade-point ranges by exam session.
- `exam_marks`: subject/student marks with draft/submitted/returned/approved states.
- `exam_results`: calculated totals, percentage, grade, pass/fail status, and publication state.
- `report_cards`: approved-result report-card records and unique card numbers.
- `exam_recheck_requests`: published-result rechecking and review decisions.
- `hr_departments`, `hr_designations`: tenant-scoped organizational structure.
- `employment_contracts`, `employment_documents`: staff contracts and restricted employment files.
- `leave_types`, `leave_balances`, `leave_applications`: leave policy, balances, requests, and approvals.
- `staff_attendance_records`: staff attendance and adjustment history.
- `salary_components`, `payrolls`, `payslips`: salary definitions, prepared payroll, and restricted payslip records.
- `transport_vehicles`, `transport_drivers`, `transport_routes`, `transport_stops`, `support_student_transport_assignments`: transport capacity and student assignment records.
- `library_categories`, `library_books`, `library_copies`, `library_support_loans`, `library_reservations`: library catalog, circulation, reservations, and fines.
- `inventory_locations`, `inventory_items`, `inventory_movements`, `inventory_assets`, `inventory_purchase_requests`: inventory stock, assets, movements, and purchase approvals.
- `notification_outbox`: tenant-scoped in-app/email/SMS/push delivery queue and status.
- `push_devices`: tenant-scoped mobile device registrations.
- `async_jobs`: tenant-scoped import/export and background job records.
- `subscription_plans`: configurable platform subscription plans, limits, currency, billing period, and modules.
- `tenant_subscriptions`: tenant-plan assignment, status, billing period, trial, grace, and period dates.
- `platform_settings`: controlled platform-wide configuration values and descriptions.
- `attendance_sessions`, `attendance_records`, `attendance_corrections`: teacher-owned attendance workflows and correction review.
- `assignments`, `assignment_submissions`, `learning_resources`: teacher assignments, student submissions, and linked resources.
- `marks_entries`: teacher marks draft/submitted/returned/approved workflow.
- `student_profile_change_requests`: permitted student profile changes with review and audit.
- `student_progress_summary`: read-only academic progress integration contract.
- `published_results`: read-only published-result integration contract for later examination module population.
- `student_fee_status`: read-only fee-status integration contract for later finance module population.
- `student_transport_assignments`, `library_loans`: read-only transport/library integration contracts for later supporting modules.

The initial migration is intentionally limited to platform and tenant lifecycle data. Tenant-owned school records will be added in later migrations with tenant key and RLS enforcement.

### Identity and access

- User
- Role
- Permission
- User-role assignment
- Session
- MFA factor
- Password reset token

### School structure

- School profile
- Academic year
- Term
- Class
- Section
- Subject
- Classroom
- Timetable
- School calendar

### Student and guardian

- Student
- Enrollment
- Guardian
- Guardian-student link
- Emergency contact
- Student document

### Teaching and learning

- Teacher assignment
- Attendance
- Assignment
- Resource
- Submission
- Marks
- Assessment

### Finance

- Fee head
- Fee plan
- Invoice
- Invoice line
- Payment
- Receipt
- Concession
- Refund
- Expense
- Reconciliation

### HR

- Employee
- Department
- Designation
- Contract
- Leave
- Staff attendance
- Salary component
- Payroll
- Payslip

### Admission

- Enquiry
- Application
- Applicant
- Document
- Assessment
- Decision
- Offer
- Enrollment conversion

### Examination

- Exam session
- Exam subject
- Schedule
- Marks entry
- Grading rule
- Result
- Report card

### Supporting modules

- Transport: vehicle, driver, route, stop, route schedule, student transport assignment.
- Library: book, copy, category, author, loan, return, reservation, fine.
- Inventory: item, stock location, stock movement, asset, purchase request, supplier.

### Shared services

- Notification
- Message
- Attachment
- Audit event
- Import/export job

## 5. Integrity Rules

- Stable primary keys.
- Foreign keys for relational records.
- Tenant-aware uniqueness constraints.
- Consistent timestamps and school-configured time-zone display.
- Created-at, updated-at, and actor fields for business-critical records.
- Soft deactivation or archival where history must remain.
- Referential integrity for all core relationships.
- Transactional financial and enrollment operations.
- Duplicate prevention for invoice, receipt, and application identifiers.
- Traceable stock movements rather than direct quantity rewrites.
- Financial posting corrections through reversal/refund/adjustment records.

## 6. Required Detailed Design Work

Before the first migration:

- Define exact entities, columns, keys, indexes, constraints, and relationships.
- Define tenant key placement and RLS policies.
- Define audit and soft-delete conventions.
- Define timestamp and time-zone strategy.
- Define money representation and rounding policy.
- Define identifier numbering scopes.
- Define retention and deletion/anonymization policy.
- Define import/export staging and audit structures.
- Define migration and rollback rules.

### Completed for the foundation slice

- Initial entity definitions and relationships.
- Initial Alembic migration and downgrade.
- Stable UUID primary keys.
- Tenant application and tenant unique slug constraints.
- Tenant application-to-tenant relationship.
- Timestamp and actor fields for audit events.
- Password hash storage and MFA secret storage.
- Platform session identifiers and revocation timestamps.
- Login history and security event fields.
- Hashed password-reset token storage and single-use timestamp.
- Verified-email timestamp on platform users.
- Tenant-aware composite foreign keys for school user/role/permission relationships.
- PostgreSQL RLS policies for all tenant-owned identity, RBAC, session, support-access, login-history, and reset-token tables.
- Tenant context is set through PostgreSQL `app.tenant_id` and bypass only for trusted platform operations.
- Tenant-aware composite foreign key from academic terms to academic years.
- Partial unique indexes enforce one active academic year per tenant and one active term per academic year.
- PostgreSQL RLS policies protect school profiles, settings, academic years, and academic terms.
- School profile, settings, year, and term changes are audit-attributable.
- Tenant-aware composite foreign keys connect academic records to tenant-matching years, classes, sections, subjects, staff, and classrooms.
- Student enrollment prevents duplicate active enrollment for a student/year in application logic.
- Tenant-aware uniqueness applies to admission numbers, employee numbers, guardian phones, class/section/subject codes, and classroom codes.
- PostgreSQL RLS protects every Phase 2 tenant-owned table.
- Phase 3 portal account links use tenant-aware foreign keys from staff, students, and guardians to school users.
- Attendance, assignment, submission, marks, profile-change, progress, result, fee, transport, and library records are tenant-scoped.
- PostgreSQL RLS protects every Phase 3 tenant-owned table.
- Admission application numbers and offer numbers are tenant-unique.
- Admission applications reference tenant-matching enquiries, academic years, and desired classes.
- Admission documents, assessments, decisions, offers, and conversions reference tenant-matching applications.
- Enrollment conversion uses tenant-aware student and enrollment foreign keys.
- PostgreSQL RLS protects every Phase 4 tenant-owned table.
- Finance records use Numeric(14,2) values and never floating-point money arithmetic.
- Fee plan, student assignment, invoice, payment, receipt, concession, refund, expense, reconciliation, and period records are tenant-scoped.
- Invoice, receipt, and fee-plan item uniqueness is tenant-aware.
- PostgreSQL RLS protects every Phase 5 tenant-owned table.
- Financial-period closure prevents overlapping closed periods and requires academic-year date bounds.
- Late fees apply once, only after configured grace period, and update total/outstanding balances.
- Refund approvals restore invoice balances without silent deletion.
- Marks and fee amounts use precision-safe Numeric storage.
- One active enrollment per student/year remains enforced by application logic.
- Transport assignments enforce route capacity and tenant-matching route/stop relationships.
- Library copies maintain availability and record issue/return transaction history.
- Inventory movements update on-hand quantities and preserve traceable stock history.
- PostgreSQL RLS protects every Phase 8 and Phase 9 tenant-owned table.
- Transport assignments enforce route capacity and tenant-matching route/stop relationships.
- Library copies maintain availability and record issue/return transaction history.
- Inventory movements update on-hand quantities and preserve traceable stock history.
- PostgreSQL RLS protects every Phase 8 supporting-module table.

## 7. Open Database Decisions

- Tenant/campus structure.
- Retention periods by data category.
- Final identifier numbering scopes.
- Final approval thresholds.
- Final payment-provider transaction structures.
- Final mobile/offline synchronization requirements.

