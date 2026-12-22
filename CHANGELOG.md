# Changelog

History is append-only and oldest first. Add new entries at EOF. Do not rewrite, move or delete prior entries; append corrections referencing the affected entry. Report implementation and verification status accurately.

## 2026-12-22 — Design baseline

- Defined the AP invoice extraction scope, reviewer and analyst workflows, and staged delivery gates.
- Established the README, delivery plan, user journey and single coding-agent brief.
- Status: documentation design only; application implementation and tests have not been run.

## 2026-12-22 — Implemented reference baseline

- Added Django 5.2/PostgreSQL foundation, Docker Compose services, session RBAC, PDF validation/storage, leased worker, canonical extraction, human review, frozen export and synthetic fixture evaluation.
- Added 24 deterministic fixture PDFs, held-out report generation and append-only changelog guard CI.
- Added local unit coverage for intake, RBAC, canonical parsing, worker fencing, review, export, metrics and changelog prefix behavior.
- Verification: 26 core tests passed locally; held-out synthetic gate passed with required-field micro precision and recall of 1.0.
- PostgreSQL locking/integration rehearsal, clean Compose start, a managed production deployment and full AP acceptance review remain unresolved.

## 2026-12-22 — Final review fixes

- Added worker publication checks for processing state, active lease and matching fencing token.
- Added approval-time correction-reason requirements and stale-revision HTTP 409 handling.
- Added extractor/correction evidence and date/version/reason filters to error analysis paths.
- Verification: 31 local tests passed after the fix pass; migration drift check reported no changes.
