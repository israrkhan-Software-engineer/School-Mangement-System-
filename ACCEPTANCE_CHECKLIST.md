# Final Acceptance Checklist

## Technical gates

- [ ] PostgreSQL migrations apply and roll back on PostgreSQL
- [ ] RLS isolation passes for every tenant-owned module
- [ ] Suspended and archived tenants lose active API access
- [ ] MFA setup, replay prevention and reauthentication pass
- [ ] RBAC positive and negative authorization tests pass
- [ ] Financial period, refund and concurrency tests pass
- [ ] Admission, exam, HR, finance and supporting workflows pass
- [ ] SAST, SCA and DAST reports are reviewed
- [ ] Docker Compose starts with secrets supplied externally
- [ ] PgBouncer routes application and worker database traffic
- [ ] Redis and Celery operate in a shared production topology
- [ ] Private document upload/download passes cross-tenant tests
- [ ] Backup and restore are demonstrated

## SRS acceptance

- [ ] All nine role-specific portals have approved role UX
- [ ] Parent-child and tenant isolation are accepted
- [ ] Attendance, timetable, assignments, results and fees are accepted
- [ ] Finance numbering, receipts, refunds and reports are accepted
- [ ] Admission to enrollment workflow is accepted
- [ ] Exam marks, publication and recheck workflows are accepted
- [ ] Supporting modules are accepted
- [ ] Notification delivery and failure visibility are accepted
- [ ] Mobile Android and iOS releases are approved
- [ ] Stakeholders approve availability, RPO, RTO and retention targets

## External approvals

- [ ] SMTP provider configured and tested
- [ ] FCM credentials configured and tested
- [ ] S3-compatible storage configured and tested
- [ ] Payment provider selected or explicitly excluded
- [ ] Android signing credentials approved
- [ ] iOS signing credentials approved
- [ ] Store account and release approvals complete
