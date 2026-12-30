# Project Implementation Plan

## 1. Purpose

This plan converts the baseline SRS (`School_Management_System_SRS_v1.0.docx`) into an approval-ready, module-by-module implementation roadmap. It does not authorize coding. Implementation begins only after the project owner approves this roadmap and the open decisions that affect scope.

## 2. Current Project Status

- Existing project files: only `School_Management_System_SRS_v1.0.docx`.
- Existing application code: none found.
- Existing configuration, database, tests, or deployment files: none found.
- SRS status: version 1.0, **Baseline Draft for Review and Approval**.
- Mandatory technology stack: Next.js, React, TypeScript, Tailwind CSS, shadcn/ui; FastAPI, Python, REST/OpenAPI; PostgreSQL, SQLAlchemy, Alembic; Redis, Celery, S3-compatible storage; Electron; React Native/Expo; Docker, Nginx, Git, GitHub.
- Current development state: discovery and roadmap only.

## 3. Scope and Planning Rules

1. The SRS is the primary source of truth.
2. Build in small phases; complete and verify one phase before beginning the next.
3. Enforce tenant and permission boundaries in backend code and data access.
4. Reuse shared APIs, models, services, components, and utilities.
5. Do not introduce features outside the SRS.
6. Do not resolve open business decisions through assumptions.
7. A phase is complete only when its required SRS requirements, migrations, APIs, UI, tests, documentation, and operational behavior are verified.

## 4. Module Dependencies

### Foundation dependencies

- **Platform tenant lifecycle** is required before tenant-scoped school operations.
- **Identity, authentication, session management, RBAC, and tenant context** are required before every protected portal.
- **Audit logging** is required for privileged and business-critical actions.
- **Shared notification and file-storage services** support later modules but should be designed before dependent workflows.
- **School profile and academic structure** are required before enrollment, timetable, attendance, assignments, and examinations.
- **Student and guardian records** are required before parent access, attendance, finance, admission conversion, transport, and library.
- **Staff records** are required before teacher assignments, HR, and payroll.

### Workflow dependencies

- Admission: enquiry/application -> document review -> assessment -> decision -> offer/acceptance -> student and enrollment creation.
- Academic: academic year/term -> class/section -> subject -> teacher assignment -> timetable -> attendance/assignments.
- Examination: exam setup -> subject allocation -> schedule -> marks entry -> validation -> review/approval -> calculation -> publication -> report card.
- Finance: fee heads/plans -> student fee assignment -> invoice -> payment -> verification -> receipt -> balance -> reports.
- HR: employee setup -> leave types -> applications/approval -> attendance/leave inputs -> payroll preparation -> payslip.
- Transport: vehicle/driver/route/stop -> capacity rules -> student assignment -> guardian visibility.
- Library: catalog/copy -> borrowing rules -> issue/return -> availability/fines -> visibility.
- Inventory: item/location -> stock movement -> minimum stock -> asset/purchase workflow.

## 5. Recommended Implementation Sequence

The sequence below refines the SRS Appendix A release sequence and preserves its dependency order.

### Phase 0 - Approval and Technical Baseline

**Objective:** Resolve blocking decisions and establish implementation conventions.

- Obtain approval of this roadmap and SRS baseline.
- Resolve open decisions that affect architecture or initial release: tenant/campus model, subscription policy, payment provider, currencies/languages, mobile strategy, offline scope, attendance devices, retention policy, service targets, and approval thresholds.
- Agree on initial release scope (Must requirements first; selected Should requirements only after core gates).
- Define repository structure, environment strategy, coding standards, test strategy, observability, and release/deployment conventions.
- Create initial architecture and database design baselines.

**Exit gate:** approved roadmap, scope, open-decision disposition, and technical baseline.

### Phase 1 - Platform and Identity Foundation

**Objective:** Establish secure tenant-aware operation.

- Tenant registration request and review.
- Tenant provisioning, lifecycle, suspension/reactivation/archive.
- Platform configuration and audit.
- School-level authentication, password reset, session management, account states, login history.
- User, role, permission, user-role assignment, and tenant context.
- RBAC and tenant isolation middleware/services.
- Super Admin MFA (mandatory for production; implementation should follow the approved security baseline).
- Support-access controls and audit.
- Shared audit event model and audit query capability.
- Shared notification primitives and private file-storage abstraction.

**SRS surfaces:** FR-001 through FR-010 identity; Super Admin requirements; security and audit requirements.

**Exit gate:** cross-tenant read/write tests, permission tests, session/revocation tests, audit tests, and tenant lifecycle workflow.

### Phase 2 - School Configuration and Academic Structure

**Objective:** Create the minimum school workspace needed by all school workflows.

- School profile and settings.
- Academic years and terms.
- Classes, sections, capacities, subjects, classrooms.
- School calendar.
- User invitation and role assignment.
- Student and guardian master records.
- Staff/employee master records.
- School dashboard and notices.
- Timetable and teacher allocation.

**SRS surfaces:** Admin FR-001 through FR-012; relevant identity and shared notification requirements.

**Exit gate:** tenant-scoped school setup, timetable creation/publishing, role assignment, and student/staff record tests.

### Phase 3 - Core Academic Portals

**Objective:** Deliver the daily academic workflows.

- Teacher dashboard, assigned roster, timetable, attendance, corrections, assignments, resources, marks draft/submission.
- Student dashboard, profile, timetable, attendance, assignments, learning resources, published results, fee status, library/transport visibility where enabled.
- Parent verification/linking, child switcher, attendance, academic progress, homework/timetable, fees/notices, transport visibility.
- Controlled parent-school communication (Should or later, based on approved scope).

**SRS surfaces:** Teacher, Student, Parent, and relevant Admin/notification requirements.

**Exit gate:** assigned-class/subject enforcement, guardian-link enforcement, attendance cutoff/correction rules, and portal-specific integration tests.

### Phase 4 - Admission and Enrollment

**Objective:** Implement the admission-to-student workflow.

- Enquiry and configurable application form.
- Document checklist and document verification.
- Application tracking and duplicate warning.
- Assessment/interview scheduling.
- Decision, offer, acceptance/decline.
- Enrollment conversion to student profile and class/section assignment.
- Account invitation and initial finance setup link.

**SRS surfaces:** Admission requirements and the admission/enrollment workflow.

**Exit gate:** complete application-to-enrollment workflow, document validation, duplicate detection, and creation of consistent student/enrollment records.

### Phase 5 - Finance

**Objective:** Deliver auditable fee and financial operations.

- Fee heads and plans.
- Student fee assignment.
- Invoice generation and numbering.
- Due dates, grace periods, and late fees.
- Concessions/scholarships with approval.
- Payment recording and receipt generation.
- Partial payments and outstanding balances.
- Refund/reversal workflows.
- Expenses and approvals.
- Reconciliation.
- Financial reports and period closing.
- Transport fee integration only when the transport module and fee policy are approved.

**SRS surfaces:** Finance requirements and fee collection workflow.

**Exit gate:** money precision tests, duplicate prevention, transaction rollback, receipt uniqueness, reversal history, reconciliation, and report totals.

### Phase 6 - Examination

**Objective:** Implement the examination-to-report-card workflow.

- Exam types/sessions and applicable class/subject setup.
- Assessment structure, maximum marks, weightage, grading/pass rules.
- Exam schedule and publication.
- Marks entry and validation.
- Draft/submitted/returned/approved states.
- Review and approval.
- Result calculation.
- Report card generation.
- Publication and visibility enforcement.
- Rechecking workflow (Should/later as approved).

**SRS surfaces:** Examination requirements and examination workflow.

**Exit gate:** marks-window enforcement, calculation consistency, approval/publish separation, hidden unpublished results, and report-card tests.

### Phase 7 - HR

**Objective:** Implement employee lifecycle and leave/payroll preparation.

- Department, designation, employee, contract, and documents.
- Onboarding, role changes, suspension/separation.
- Leave types, balances, applications, approvals.
- Staff attendance and adjustments.
- Payroll preparation using approved attendance/leave inputs.
- Salary slips and HR reports.
- Approval thresholds and payroll policies.

**SRS surfaces:** HR requirements.

**Exit gate:** employee lifecycle, leave balance correctness, approved-input payroll, restricted salary slips, and HR report tests.

### Phase 8 - Supporting Modules

**Objective:** Integrate optional modules into existing portals.

- Transport: vehicle, driver, route, stop, schedule, student assignment, capacity, guardian visibility and notices.
- Library: catalog, copy availability, circulation, rules, reservations, fines, own-loan visibility.
- Inventory: item catalog, locations, movements, minimum stock, assets, purchase requests, audit.

**SRS surfaces:** supporting module requirements and supporting-module acceptance criteria.

**Exit gate:** module enablement per tenant, role/portal access, transaction integrity, and cross-module permissions.

### Phase 9 - Mobile, Integrations, and Production Hardening

**Objective:** Complete mobile and operational readiness.

- Mobile authentication and role-specific navigation.
- Mobile home and core workflows.
- Push notification integration.
- Camera/file upload with validation.
- Offline scope only if approved.
- Payment, email/SMS/push, and object-storage adapters.
- Import/export jobs.
- Performance, accessibility, browser compatibility, backup/restore, observability, and recovery validation.
- Production deployment, monitoring, runbooks, role-based user guides, and support procedures.

**SRS surfaces:** mobile requirements, external interfaces, NFRs, reports, documentation, and acceptance criteria.

**Exit gate:** approved release readiness, production security review, backup restore demonstration, cross-tenant tests, and acceptance evidence.

## 6. Phase Completion Checklist

Every phase must provide:

- SRS requirement traceability.
- Database migration and rollback strategy.
- Backend schemas, routes, services, repositories, authorization, and tenant context.
- Frontend portal behavior and required states.
- Validations and business-rule enforcement.
- Focused unit, integration, authorization, and tenant-isolation tests.
- Audit and notification behavior where required.
- API/OpenAPI documentation.
- Operational and user documentation updates.
- Known limitations and open decisions.
- Owner approval before the next phase begins.

## 7. Initial Release Scope Recommendation

- **Initial production release:** Phases 0-3 and the Must requirements within them.
- **Next release:** Phase 4 and the approved Must requirements of Phase 5.
- **Following releases:** Phase 6, Phase 7, Phase 8, and selected Should requirements.
- **Production mobile and scale release:** Phase 9 after web core workflows are stable.

This recommendation preserves the SRS Appendix A sequence but does not override stakeholder approval.

## 8. Blocking Open Decisions

The following SRS decisions must be resolved before affected implementation:

- Tenant structure: one tenant per school versus groups/campuses.
- Subscription plans, trial, billing cycle, grace period, and suspension policy.
- Payment providers and supported cash/bank transfer workflows.
- Currency and language launch requirements.
- Mobile delivery strategy and whether one app serves all roles.
- Offline scope and conflict resolution.
- Attendance device requirements.
- Retention and deletion/anonymization policy.
- Availability, performance, RPO, RTO, and budget targets.
- Approval thresholds and approver roles for concessions, refunds, expenses, and payroll.

No major decision is to be inferred from the SRS's proposed baselines.

