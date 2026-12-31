# Document Extraction Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a complete runnable Django/PostgreSQL document extraction workbench with private PDF intake, deterministic extraction, human review, frozen export, evaluation, and operations documentation.

**Architecture:** A server-rendered Django modular monolith owns authentication, RBAC, intake, review, audit, evaluation adapters, and job management. PostgreSQL stores documents and leased jobs; a separate worker process claims jobs and runs a bounded local extraction process; private PDFs live in a volume outside static media.

**Tech Stack:** Python 3.12, Django 5.2, PostgreSQL 16, pypdf, ReportLab, pytest, Docker Compose.

**Spec:** `/home/ubuntu/Github/docsystem/IMPLEMENTATION-PROMPT.md`

## Global Constraints

- Use Django 5.2 on Python 3.12 and PostgreSQL for all locking, race, lease, and integration tests.
- Bind the development web port only to localhost and never expose private PDFs as static media.
- Enforce a 10 MiB upload limit and 25-page limit, reject encrypted/malformed/zero-page PDFs, and stream uploads into bounded temporary storage.
- All private routes require authentication; Clerk/Reviewer/Analyst/Admin authorization is enforced server-side and object access is nonrevealing.
- Keep candidate snapshots immutable and freeze only validated approved payloads; audit events are append-only in application paths.
- Preserve `CHANGELOG.md` bytes exactly as a prefix and append dated entries only.
- Synthetic fixtures are evaluation-only; do not imply enterprise accuracy or production readiness.

## Review Focus

- Duplicate uploads racing with staged file writes: validate that exactly one document/job exists and the orphaned staged file is removed. Owning task: Intake.
- Stale worker claims: verify a lease/token mismatch cannot publish snapshots or change document state. Owning task: Worker.
- Ambiguous evidence: verify multiple distinct invoice numbers produce `ambiguous`, null, and competing evidence rather than guessing. Owning task: Extractor.
- Stale review tabs: verify revision conflict returns 409 and leaves the draft/decision unchanged. Owning task: Review.
- Correction filters: verify reason filters narrow numerators while base date/version denominators remain unchanged. Owning task: Error Analysis.

---

### Task 1: Scaffold Django and infrastructure

**Files:**
- Create: `manage.py`, `config/settings.py`, `config/urls.py`, `config/asgi.py`, `config/wsgi.py`
- Create: `requirements.txt`, `requirements-dev.txt`, `.env.example`, `.gitignore`, `Dockerfile`, `compose.yaml`
- Create: `workbench/__init__.py`, `workbench/apps.py`, `workbench/models.py`, `workbench/admin.py`
- Test: `tests/test_smoke.py`

**Interfaces:**
- Consumes: Django and PostgreSQL environment variables from `.env.example`.
- Produces: `django-admin` commands, `workbench` app, migration-ready PostgreSQL settings, web/worker/db services.

- [ ] **Step 1: Write failing smoke tests**
  - Add tests asserting `/login/` responds 200 and `/documents/` redirects unauthenticated users.
- [ ] **Step 2: Run the smoke tests and verify they fail before implementation**
  - Run: `pytest -q tests/test_smoke.py`
- [ ] **Step 3: Scaffold Django and Compose**
  - Pin Django 5.2, pypdf, psycopg, ReportLab, pytest, and pytest-django versions.
  - Add wait-for-database behavior or a Compose init service before migrations/worker startup.
- [ ] **Step 4: Run smoke tests and verify they pass**
- [ ] **Step 5: Commit the foundation**

### Task 2: Authentication and role model

**Files:**
- Create: `workbench/auth.py`, `workbench/middleware.py`, `workbench/decorators.py`
- Modify: `workbench/models.py`
- Test: `tests/test_rbac.py`

**Interfaces:**
- Produces: `RoleChoices` with Clerk, Reviewer, Analyst, Admin; `role_for(request)`.
- Consumes: Django `User`, session authentication, and protected route decorators.

- [ ] **Step 1: Write failing RBAC tests**
  - Assert private routes require login and object URL guessing returns 404.
  - Assert role-scoped actions return 403 for forbidden roles.
- [ ] **Step 2: Run RBAC tests and verify they fail**
- [ ] **Step 3: Implement custom role fields and server-side guards**
- [ ] **Step 4: Run RBAC tests and verify they pass**
- [ ] **Step 5: Commit authentication and authorization**

### Task 3: Document intake, storage, and deduplication

**Files:**
- Create: `workbench/intake.py`, `workbench/storage.py`, `workbench/forms.py`
- Create: `workbench/templates/workbench/upload.html`, `workbench/templates/workbench/status.html`
- Create: `workbench/management/commands/seed_demo.py`
- Modify: `workbench/models.py`, `workbench/views.py`, `config/urls.py`
- Test: `tests/test_intake.py`

**Interfaces:**
- Produces: `validate_upload`, `store_pdf`, `create_document_and_job`, and `serve_document`.
- Produces: `Document`, `ExtractionJob`, and immutable SHA-256 unique digest.
- Consumes: pypdf parsing, private PDF volume, PostgreSQL transactions.

- [ ] **Step 1: Write failing intake tests**
  - Cover 10 MiB/25-page bounds, signature/MIME/extension mismatch, malformed/encrypted/zero-page PDFs, duplicate races, and opaque download IDs.
- [ ] **Step 2: Run intake tests and verify they fail**
- [ ] **Step 3: Implement bounded staged writes, digest deduplication, and document/job creation**
- [ ] **Step 4: Implement upload/status views and demo seed command**
- [ ] **Step 5: Run intake tests and verify they pass**
- [ ] **Step 6: Commit intake functionality**

### Task 4: Canonical extractor and fixture management

**Files:**
- Create: `workbench/extraction.py`, `workbench/canonical.py`, `workbench/fixtures.py`
- Create: `workbench/management/commands/generate_fixtures.py`
- Create: `fixtures/manifest.json`
- Test: `tests/test_extraction.py`, `tests/test_canonical.py`, `tests/test_metrics.py`

**Interfaces:**
- Produces: `InvoiceExtractor.extract(text, page_text) -> CandidateSnapshot`.
- Produces: `normalize_money`, `normalize_date`, `validate_payload`.
- Consumes: pypdf text, fixture manifest labels, schema `1.0`, extractor `rules-1.0.0`.

- [ ] **Step 1: Write failing canonical/extraction tests**
  - Cover all eight fields, ambiguous invoice numbers, date ambiguity, grouping, currency ambiguity, mismatched totals, multi-page evidence, and scanned no text.
- [ ] **Step 2: Run tests and verify they fail**
- [ ] **Step 3: Implement canonical validation and deterministic labelled extraction**
- [ ] **Step 4: Generate at least 24 fixtures, minimum 12 per split, including correction-example**
- [ ] **Step 5: Run extraction and canonical tests and verify they pass**
- [ ] **Step 6: Commit extractor and fixtures**

### Task 5: Leased worker and extraction subprocess

**Files:**
- Create: `workbench/worker.py`, `workbench/subprocess_extract.py`
- Create: `workbench/management/commands/run_extraction_worker.py`
- Modify: `workbench/models.py`
- Test: `tests/test_worker.py`

**Interfaces:**
- Produces: `claim_next_job`, `run_job`, and stale-token guarded completion.
- Consumes: `available_at`, `attempt_count`, `lease_expires_at`, fresh fencing token.

- [ ] **Step 1: Write failing worker tests**
  - Cover lease expiry, retry schedules, three-attempt exhaustion, no-text/no-retry, stale token, and exactly one fallback snapshot.
- [ ] **Step 2: Run worker tests and verify they fail**
- [ ] **Step 3: Implement bounded subprocess parsing and transactional job claim/publication**
- [ ] **Step 4: Run worker tests and verify they pass**
- [ ] **Step 5: Commit worker implementation**

### Task 6: Reviewer workflow and audit

**Files:**
- Create: `workbench/review.py`, `workbench/forms.py`, `workbench/audit.py`
- Create: `workbench/templates/workbench/queue.html`, `workbench/templates/workbench/review_detail.html`
- Create: `workbench/templates/workbench/login.html`
- Modify: `workbench/models.py`, `workbench/views.py`, `config/urls.py`
- Test: `tests/test_review.py`

**Interfaces:**
- Produces: revision conflict 409, draft save, explicit approve/reject actions, correction records, and append-only audit events.
- Consumes: candidate snapshots, reviewer IDs, review revision row locks.

- [ ] **Step 1: Write failing review tests**
  - Cover stale revisions, required correction reasons, `other` note, partial draft, approval validation, rejection reason, and terminal-state immutability.
- [ ] **Step 2: Run review tests and verify they fail**
- [ ] **Step 3: Implement locked draft/decision transactions and event append**
- [ ] **Step 4: Add queue/detail/login and protected PDF response**
- [ ] **Step 5: Run review tests and verify they pass**
- [ ] **Step 6: Commit review workflow**

### Task 7: Immutable export

**Files:**
- Create: `workbench/exporting.py`
- Modify: `workbench/views.py`, `config/urls.py`
- Test: `tests/test_export.py`

**Interfaces:**
- Produces: `GET /documents/<uuid>/export.json` for approved Reviewer/Admin records.
- Produces: stable UTF-8 attachment bytes and per-download audit event.

- [ ] **Step 1: Write failing export tests**
  - Assert pending/rejected/no-role 404/403 behavior and approved stable bytes.
- [ ] **Step 2: Run export tests and verify they fail**
- [ ] **Step 3: Implement frozen export serialization**
- [ ] **Step 4: Run export tests and verify they pass**
- [ ] **Step 5: Commit export implementation**

### Task 8: Evaluation CLI and error analysis

**Files:**
- Create: `workbench/evaluation.py`, `workbench/metrics.py`
- Create: `workbench/management/commands/evaluate_extraction.py`
- Create: `workbench/templates/workbench/error_analysis.html`
- Modify: `workbench/views.py`, `config/urls.py`
- Test: `tests/test_evaluation.py`, `tests/test_error_analysis.py`

**Interfaces:**
- Produces: field TP/FP/FN metrics, exact-match counts, clean-text cohort, held-out gate report, and JSON output.
- Produces: approved-record correction denominators and reason-filtered numerators.

- [ ] **Step 1: Write failing hand-calculated metric and report tests**
- [ ] **Step 2: Run tests and verify they fail**
- [ ] **Step 3: Implement real-adapter evaluation and error-analysis aggregation**
- [ ] **Step 4: Run tests and verify pass**
- [ ] **Step 5: Commit evaluation and reporting**

### Task 9: PostgreSQL integration, end-to-end, and CI

**Files:**
- Create: `pytest.ini`, `tests/conftest.py`, `tests/test_postgres_integration.py`, `tests/test_e2e.py`
- Create: `.github/workflows/ci.yml`
- Create: `.github/scripts/check-changelog-prefix.py` or equivalent
- Test: all PostgreSQL integration and end-to-end tests

**Interfaces:**
- Consumes: real PostgreSQL database/locks in CI and local test runs.
- Produces: migration drift, fixture, suite, evaluation gate, and changelog guard checks.

- [ ] **Step 1: Write failing integration and e2e tests**
  - Cover dedupe race, RBAC, escaped evidence, lease expiry, stale worker, revision conflict, immutable approval/export, and fixture upload-to-export.
- [ ] **Step 2: Run integration tests in PostgreSQL and verify failures expose missing behavior**
- [ ] **Step 3: Implement CI services and guards**
- [ ] **Step 4: Run focused integration suite and e2e suite**
- [ ] **Step 5: Commit CI and integration tests**

### Task 10: Documentation and delivery status

**Files:**
- Modify: `README.md`, `CHANGELOG.md`, `PLAN.md`
- Create: `CONTRIBUTING.md`, `docs/INDEX.md`, `docs/architecture.md`, `docs/review-workflow.md`, `docs/evaluation.md`, `docs/security-and-privacy.md`, `docs/operations.md`
- Test: setup rehearsal, migration, fixture generation, evaluation, and CI commands

**Interfaces:**
- Produces: reproducible setup, backup/restore, role matrix, benchmark limitations, backup guidance, and changelog guard.

- [ ] **Step 1: Write the documentation suite and preserve existing changelog prefix**
- [ ] **Step 2: Run clean migration and fixture/evaluation commands**
- [ ] **Step 3: Run the full test suite and held-out gate**
- [ ] **Step 4: Update plan and README status only for evidence actually observed**
- [ ] **Step 5: Append the dated factual changelog entry**
- [ ] **Step 6: Commit documentation and delivery state**
