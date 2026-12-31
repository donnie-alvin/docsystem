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

## 2026-12-31 — Workflow integrity remediation

- Added explicit extraction-job completion fields, fenced claim/publish/retry/fallback handling, exact lease expiry, and additive migration reconciliation.
- Added strict grouped-decimal validation and evidence-preserving ambiguous money handling.
- Added locked review revisions, immutable approval provenance fields, protected rejection/audit details, role-aware navigation, and deterministic approved export metadata.
- Added migration serialization without concurrent web/worker migration startup.
- Verification: 38 pytest tests passed locally at 4d710e44d079b47bcb986a9c3422cb9b293d4e3a plus subsequent repair commits; migration drift reported no changes; 24 fixtures generated; held-out required-field micro precision and recall passed at 1.0.
- GitHub-hosted CI, browser Playwright journey, production restore rehearsal, live deployment and human release approval remain unresolved.

## 2026-12-31 — PR correction checkpoint

- Corrected worker queue scanning to skip disputed and terminal jobs and continue to the next eligible claim.
- Added bounded subprocess payload validation, review bound forms, frozen legacy/new approval export payload fields, and a follow-on export migration.
- Added Chromium browser journey coverage and expanded CI to include migration, PostgreSQL, benchmark, browser and changelog checks.
- Verification at this checkpoint: migration drift is clean; 43 non-browser PostgreSQL tests passed; 24 fixtures generated; held-out required-field precision/recall 1.0; changelog guard 3 tests passed.
- The Chromium journey could not complete in the disposable live-server container because navigation timed out; GitHub-hosted execution remains blocked until the owner resolves account billing and the Actions job starts.
