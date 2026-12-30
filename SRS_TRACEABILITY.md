# SRS Requirement Traceability — Initial Audit

**Baseline:** `School_Management_System_SRS_v1.0.docx`  
**Audit date:** 2026-12-29  
**Status:** Initial code review; not stakeholder acceptance or a production certification.
**Gap-closure plan:** Web workflow implementation is in progress. Live provider integration is intentionally unconfigured by owner decision; remaining business and production targets still require decisions and acceptance. The owner will perform manual testing, so no automated tests or builds are being run for the current work.

## Status definitions

- **Partial** — some relevant code exists, but the requirement is not complete across the required UI, integrations, tests, or acceptance evidence.
- **Not implemented / not found** — no implementation or supporting evidence was found in the reviewed workspace.
- **Decision pending** — scope or behavior is still an SRS open decision; no behavior is assumed here.
- **Unverified** — a target or acceptance condition exists, but there is no evidence that it has been measured or accepted.

Backend routes/services are evidence of implementation work, not proof that the full end-user workflow meets the SRS. The web application has dedicated Admissions, Examinations, Finance, HR and supporting-module workspaces, but many requirements and acceptance checks remain incomplete. The mobile app has a login and a role-aware home screen.

## Functional requirements

| SRS section | Requirement IDs | Initial status | Evidence and remaining work |
|---|---|---|---|
| 5.1 Identity, authentication and access | FR-001, FR-007, FR-008, FR-010 | Partial | User/role APIs, MFA setup, account status and role-switch API exist. Invitation delivery, production MFA enforcement/recovery, complete account-state UX and role-switch UI need verification or implementation. |
| 5.1 Identity, authentication and access | FR-002–FR-006, FR-009 | Partial | Authentication, password reset, permission checks, tenant context, sessions and login history have backend code. Full portal coverage, production configuration and broader security tests remain. |
| 5.2 Super Admin | FR-001–FR-008 | Partial | Tenant review/lifecycle, plans, usage, settings, audit, support access and platform users have APIs and a web control center. End-to-end acceptance and operational monitoring evidence remain. |
| 5.2 Super Admin | FR-009 | Partial | Dashboard counts exist; service alerts and complete subscription/health monitoring have not been verified. |
| 5.3 School Admin | FR-001–FR-011 | Partial | Configuration, academic, student/staff, notice, timetable and dashboard backend code exists. The web UI covers only selected create/list views, not all administration, invitations, calendar, policy configuration, alerts and complete workflows. |
| 5.3 School Admin | FR-012 | Not implemented / not found | No permission-aware school-record export workflow was found. Async job records alone do not provide export behavior. |
| 5.4 Teacher | FR-001–FR-009 | Partial | Teacher dashboard, roster, attendance, corrections, assignments, resources and marks APIs exist. The web dashboard is mainly a read view; complete attendance/assignment/marks workflows and verification are missing from the UI/test evidence. |
| 5.4 Teacher | FR-010 | Not implemented / not found | Controlled parent-teacher communication was not found; this is a Could requirement. |
| 5.5 Student | FR-001–FR-010 | Partial | Student APIs expose profile, timetable, attendance, assignments, resources, published results and related read-only information. The web/mobile experiences do not yet demonstrate all required interactions and summaries end to end. |
| 5.6 Parent / Guardian | FR-001–FR-009 | Partial | Guardian verification/linking and child-data APIs exist. A complete child switcher and polished parent workflows/alerts are not demonstrated in the current UI. |
| 5.6 Parent / Guardian | FR-010–FR-011 | Not implemented / not found | Parent-school communication and consent/acknowledgement workflows were not found. FR-011 is Could. |
| 5.7 Finance | FR-001–FR-011, FR-013–FR-014 | Partial | Finance APIs cover fee structures, assignments, invoices, payments, concessions, refunds, expenses, reconciliation, periods and reports. A permission-aware web workflow now covers fee heads/plans, plan charges, student assignments, invoices, payments, concession/refund review, expenses, reconciliation, period close and summary reporting. Live API/role acceptance, complete currency-aware reporting, full approval policy configuration and requirement-level tests remain. |
| 5.7 Finance | FR-012 | Decision pending / partial | A transport fee-head can be configured, but a complete transport-to-fee billing workflow was not verified. |
| 5.8 HR | FR-001–FR-008 | Partial | A permission-aware HR workspace now supports department and contract records, leave applications and review, attendance entry, payroll preparation/approval and payslip viewing. Employee self-service, document/designation workflows, complete payroll configuration and manual acceptance remain. |
| 5.9 Admissions | FR-001–FR-009 | Partial | Backend APIs/services and a permission-aware web workflow now cover enquiries, applications, document checklist/upload, assessments, decisions, offers and enrollment conversion. The web production build passes. Dedicated admissions workflow tests, live API acceptance, complete SRS criterion mapping and stakeholder sign-off remain. |
| 5.10 Examinations | FR-001–FR-010 | Partial | Backend APIs/services cover setup, schedules, grading, marks, approvals, results, report cards, publication and rechecking. A permission-aware web workspace now covers exam sessions, subject setup, scheduling, marks entry/review, result calculation/review, report cards and publication. TypeScript validation passes; live API/role acceptance, recheck-review UX, full SRS mapping and requirement-level tests remain. |
| 5.11 Transport | FR-001–FR-005 | Partial | A permission-aware workspace now supports vehicles, drivers, routes, stops and student assignments. Schedules, guardian-facing views and capacity/access acceptance remain. |
| 5.11 Transport | FR-006 | Not implemented / not found | Route-change notifications were not found; this is a Could requirement. |
| 5.12 Library | FR-001–FR-002, FR-004–FR-006 | Partial | A permission-aware workspace now supports categories, books, copies, loan issue/return and reservations. Complete rules and manual acceptance remain; circulation records require manual IDs where lookup endpoints are unavailable. |
| 5.12 Library | FR-003 | Not implemented / not found | Configurable borrowing limits and loan periods by user type were not found. |
| 5.13 Inventory | FR-001–FR-006 | Partial | A permission-aware workspace now supports items, stock movements, locations, assets, low-stock review and purchase-request creation. Review actions are limited by the missing purchase-request listing endpoint; request history, approver discovery and audit acceptance remain incomplete. |
| 5.14 Notifications and communication | FR-001–FR-006 | Partial / not implemented | An API queues notifications and an outbox model exists. There is no verified in-app inbox/read state/preferences/template-management UI. Delivery adapters are placeholders; delivery status and failure visibility are incomplete. |
| 5.15 Mobile application | FR-001–FR-003 | Partial | Responsive web exists; the Expo app has login and a role-aware home screen. Mobile role workflows are not complete. |
| 5.15 Mobile application | FR-004–FR-005 | Partial | Push-device registration and a document-upload API exist, but provider delivery and mobile push/upload UX are not demonstrated. |
| 5.15 Mobile application | FR-006 | Decision pending / in progress | Owner selected offline actions with later sync. Which screens/actions are available offline, sensitive-data caching rules, and conflict resolution still need confirmation before implementation can be accepted. |
| 5.15 Mobile application | FR-007 | Not implemented / not found | Supported Android/iOS versions and the release/update policy have not been defined. |

## Business rules, data, reports and interfaces

| SRS area | Initial status | Remaining verification/work |
|---|---|---|
| BR-001–BR-003 tenant identity/isolation | Partial | Tenant context, RLS and some cross-tenant tests exist. Isolation must be tested for every module, file, report, export and background job. |
| BR-004–BR-007 enrollment, guardian, attendance and results | Partial | Backend workflow code exists for parts of these rules. Requirement-level edge-case and cross-module tests are missing. |
| BR-008–BR-010 financial history, numbering and approval limits | Partial / decision pending | Finance workflows and audit code exist; provider flows and stakeholder-approved approval thresholds remain. |
| BR-011–BR-015 permissions, configuration, transport, library and inventory | Partial | Core backend controls/models exist; complete policy configuration and module-level authorization acceptance evidence remain. |
| 7.1–7.2 data domains and integrity | Partial | Many ORM models, migrations and constraints exist. Retention/deletion rules, privacy review, production encryption and full data-domain verification remain. |
| 7.3 import/export | Not implemented / not found | No preview, row-level validation, confirmation, duplicate report or completed import/export processor was found. The Celery import/export task currently returns the job ID without processing records. |
| 8.1 user interface | Partial | Responsive styling, labels and some loading/error states exist. Full accessibility, workflow confirmations, pagination/filtering and keyboard testing have not been demonstrated. |
| 8.2 external interfaces | Partial | Configuration hooks exist, but live payment, email, SMS, push and storage providers/callback verification are not demonstrated. |
| 8.3 hardware | Not required for initial release | No specialized hardware integration is required by the baseline; optional devices remain out of scope unless approved. |
| 11 reports and analytics | Partial | Some summary/report endpoints exist. The full portal report set, required filters, export permissions and reconciliation evidence remain. |

## Non-functional requirements

| SRS requirement | Initial status | Evidence gap |
|---|---|---|
| NFR-001 Performance | Unverified | No agreed-load benchmark or 95th-percentile measurement. |
| NFR-002 Scalability | Partial / unverified | Multi-tenant architecture exists; scale testing is absent. |
| NFR-003 Availability | Decision pending / unverified | 99.5% target is proposed and requires approval; no uptime evidence. |
| NFR-004 Security | Partial | Security controls exist, but production HTTPS, secrets handling and deployment review need verification. |
| NFR-005 Tenant isolation | Partial | Some isolation tests exist; module/file/job/report/export coverage is not demonstrated. |
| NFR-006 Usability | Partial | Role-based UI exists, but workflows are incomplete and user acceptance is pending. |
| NFR-007 Accessibility | Unverified | No WCAG 2.1 AA audit or key-journey test evidence. |
| NFR-008 Browser compatibility | Unverified | No supported-browser test matrix/evidence. |
| NFR-009 Mobile support | Decision pending / unverified | OS support policy and release testing are missing. |
| NFR-010 Maintainability | Partial | Architecture and setup docs exist but contain inconsistent implementation status; traceability is now being established. |
| NFR-011 Reliability | Partial | Some transactional protections exist; full duplicate-submission and critical-workflow tests are missing. |
| NFR-012 Backup | Partial | Backup/restore scripts exist; a restore demonstration has not been recorded. |
| NFR-013 Recovery | Decision pending / unverified | Proposed RPO/RTO require approval and operational testing. |
| NFR-014 Auditability | Partial | Audit events exist for selected actions; coverage across all critical actions is not verified. |
| NFR-015 Localization | Partial / decision pending | Time zone/currency settings exist; language/date-format scope (including Urdu) is undecided. |
| NFR-016 Observability | Partial | Health endpoints exist; centralized logs, error monitoring and operational alerts are not demonstrated. |

## Test and acceptance evidence

- Backend test run on 2026-12-29: **26 passed**.
- Web production build after integrating the Finance and Examinations workflows: **passed**. This verifies compilation and type checking, not live API or role-based acceptance.
- TypeScript check after adding the Phase 2 examinations workflow: **passed**. No new production build or live API acceptance has been run for this change.
- The tests cover selected tenant/authentication/configuration, portal, finance and health cases. There are no dedicated phase 4, phase 6, phase 7 or phase 8 workflow test files, and no frontend/mobile acceptance suite was found.
- The SRS acceptance criteria in section 13 are **not yet accepted**. In particular, nine role-appropriate portals, complete module workflows, cross-tenant file/report/job isolation, notification failure visibility, mobile releases and a backup-restore demonstration need evidence. The owner will manually test current changes; no automated test/build was run for the current HR/supporting-workspace implementation.

## Decisions requiring owner/stakeholder confirmation

These are not resolved by this audit; implementation must not silently assume answers.

| Decision from SRS section 14.3 | Status |
|---|---|
| One tenant per school vs. school groups/multiple campuses | Open |
| Subscription plans, trial, billing cycle, grace period and suspension policy | Open |
| Payment gateways and supported cash/bank-transfer workflows | Manual-only approved for current scope; no live gateway |
| Currency/language launch scope; Urdu and multi-currency | Open |
| Mobile delivery strategy and one app vs. role-specific apps | Open |
| Offline screens/actions and conflict resolution | Direction approved: offline actions with later sync; detailed scope and conflict rules open |
| Attendance device requirements | Open |
| Retention, deletion and anonymization policy | Open |
| Availability, performance, RPO and RTO targets | Open |
| Approval thresholds and approver roles for concessions, refunds, expenses and payroll | Open |

## Documentation consistency

The existing status documents previously disagreed about phase completion and supporting modules. Their summaries have been revised, but phase rows still describe backend implementation slices, not stakeholder acceptance. Use this register for the current requirement-gap view and update it as features are implemented and accepted.
