# Docsystem Workflow Integrity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remediate the reviewed Docsystem baseline into a fenced, revision-safe, role-aware workbench with evidence-backed CI and release handoff.

**Architecture:** Keep the existing Django/PostgreSQL monolith and add explicit lifecycle fields and transaction services. Worker state changes occur only inside row-lock transactions; review mutations compare immutable claim/document revisions; approval payloads become the single export source.

**Tech Stack:** Python 3.12, Django 5.2, PostgreSQL 16, pypdf, pytest/pytest-django, Docker Compose, Chromium/Playwright if available.

**Spec:** `docs/superpowers/specs/2026-12-31-docsystem-workflow-integrity-design.md`

## Global Constraints

- Django 5.2/Python 3.12/PostgreSQL and server-rendered templates remain unchanged.
- One PDF per intake, 10 MiB/25 pages, exact-byte digest deduplication, and private opaque source paths.
- Three total claims; retry delays 5 and 30 seconds; 90-second lease; 30-second extraction timeout; timeout shorter than lease.
- Eight canonical fields: supplier_name, invoice_number, invoice_date, due_date, currency, subtotal, tax, total.
- Approved exports use schema 1.0 unless an approved change exists and use immutable approval provenance.
- No OCR, hosted inference, multi-tenancy, billing, ERP, payments, production changes, or real-invoice test data.

## Review Focus

- Claim expiry at exact lease boundary: add tests with `lease_expires_at == now` so stale publication/retry is rejected.
- Same claim crashes: reclaim must not increment attempt count twice; add crash/reclaim assertions.
- Partial/candidate absent approval: compare all eight canonical fields with null/missing semantics.
- Whitespace/`other` rejection and correction reasons: retain submitted data and return bound field errors.
- Legacy contradictory state: migration test proves no automatic reprocessing and reports counts without changing decisions.

---

### Task 1: Add Worker Lifecycle Schema and Migration Reconciliation

**Files:**
- Create: `workbench/migrations/0005_worker_completion.py`
- Modify: `workbench/models.py`
- Modify: `workbench/worker.py`
- Modify: `workbench/management/commands/run_extraction_worker.py`
- Test: `tests/test_worker.py`

**Interfaces:**
- `ExtractionJob.completed_at: DateTimeField | null`
- `ExtractionJob.completed_outcome: CharField | null`
- `ExtractionJob` exposes an immutable claim identity tuple `(id, document_id, fencing_token)`.
- `claim_next_job(now=None) -> ClaimIdentity | None`
- `reclaim_expired(now=None) -> int`
- `publish_candidate(claim, snapshot, outcome=None) -> bool`
- `retry_claim(claim, retry_at) -> bool`
- `finalize_failed_claim(claim, reason) -> bool`

- [ ] **Step 1: Add failing model/job tests for completed jobs, 3-attempt boundaries, exact expiry, stale effects, and once-only fallback.**

```python
def test_completed_job_is_never_claimed_again():
    document = Document.objects.create(... state="needs_review")
    job = ExtractionJob.objects.create(... completed_at=timezone.now())
    assert claim_next_job() is None
```

- [ ] **Step 2: Run `pytest tests/test_worker.py -q` and confirm the new tests fail.**

Run: `pytest tests/test_worker.py -q`
Expected: FAIL against the current worker/model contract.

- [ ] **Step 3: Add additive `completed_at`/outcome fields and migrate legacy unambiguous terminal/review-ready jobs completed.**

Implementation must preserve terminal candidates and approvals, and migration tests must report but not modify contradictory rows.

- [ ] **Step 4: Replace `worker.py` with PostgreSQL-lock claim/publish/retry/finalize functions.**

Claims use deterministic `available_at, id` ordering and `select_for_update(skip_locked=True)`. They recheck queued/retryable document state, due lease/job, active lease, and remaining attempts. Claims increment attempt_count exactly once and persist a fresh UUID token and 90-second lease.

- [ ] **Step 5: Update the worker command to claim, parse outside transactions, pass immutable claim identity, and handle timeout/malformed/execution/no-text/fallback outcomes.**

- [ ] **Step 6: Run worker tests and migration check.**

Run: `pytest tests/test_worker.py -q && python manage.py makemigrations --check --dry-run`

- [ ] **Step 7: Commit.**

```bash
git add workbench/models.py workbench/worker.py workbench/management/commands/run_extraction_worker.py workbench/migrations/ tests/test_worker.py
git commit -m "fix worker lifecycle and lease fencing"
```

### Task 2: Canonicalize Values and Evidence

**Files:**
- Modify: `workbench/canonical.py`
- Modify: `workbench/extraction.py`
- Modify: `workbench/intake.py`
- Modify: `workbench/subprocess_extract.py`
- Test: `tests/test_extraction.py`
- Test: `tests/test_intake.py`

**Interfaces:**
- `normalize_money(value: str) -> str | None`
- `normalize_date(value: str) -> str | None`
- `validate_payload(payload: dict) -> tuple[dict, dict[str, list[str]]]`
- `extract_invoice(text: str) -> dict[str, Evidence]` preserves eight fields and evidence status.

- [ ] **Step 1: Add failing canonical tests for accepted/rejected grouping, decimal boundaries, currency, dates, nullable due date, subtotal/tax/total reconciliation, and length cap.**

- [ ] **Step 2: Run `pytest tests/test_extraction.py tests/test_intake.py -q` and confirm failure.**

- [ ] **Step 3: Implement one canonical validator and normalize extraction/review/export through it.**

- [ ] **Step 4: Preserve extracted/missing/ambiguous/unparseable evidence, 1-based page and capped real snippets.**

- [ ] **Step 5: Bound subprocess output/time/memory where the runtime supports it and document the exact enforced isolation.**

- [ ] **Step 6: Run extraction/intake tests.**

Run: `pytest tests/test_extraction.py tests/test_intake.py -q`

- [ ] **Step 7: Commit.**

```bash
git add workbench/canonical.py workbench/extraction.py workbench/intake.py workbench/subprocess_extract.py tests/test_extraction.py tests/test_intake.py
git commit -m "fix canonical extraction and evidence"
```

### Task 3: Make Review Forms Atomic and Usable

**Files:**
- Modify: `workbench/forms.py`
- Modify: `workbench/review.py`
- Modify: `workbench/views.py`
- Modify: `workbench/templates/workbench/review_detail.html`
- Test: `tests/test_review.py`
- Test: `tests/test_rbac.py`

**Interfaces:**
- Bound fields: all eight canonical names, revision, correction reasons, `other_note`, and reject reason.
- `save_draft(document, actor, submitted_revision, fields, reasons, other_note) -> (bool,status,errors)`
- `approve_document(...) -> (approval|None, status_code|None, errors)`
- `reject_document(...) -> (success,status_code,errors)`

- [ ] **Step 1: Add failing tests for bound prefill/errors, missing/invalid revision 400, stale 409, actor draft events, one-time decision revision, and terminal state 409/400 behavior.**

- [ ] **Step 2: Run `pytest tests/test_review.py tests/test_rbac.py -q` and confirm failure.**

- [ ] **Step 3: Implement bound Django forms and structured per-field/summary rendering.**

- [ ] **Step 4: Lock documents and every review mutation inside one transaction; never permit mutation outside the lock.**

- [ ] **Step 5: Compare all eight candidate/final values, use normalized differences and preserve append-only correction history.**

- [ ] **Step 6: Run review/RBAC tests.**

Run: `pytest tests/test_review.py tests/test_rbac.py -q`

- [ ] **Step 7: Commit.**

```bash
git add workbench/forms.py workbench/review.py workbench/views.py workbench/templates/workbench/review_detail.html tests/test_review.py tests/test_rbac.py
git commit -m "fix review revisions and bound forms"
```

### Task 4: Freeze and Export Approved Payloads

**Files:**
- Modify: `workbench/models.py`
- Modify: `workbench/exporting.py`
- Modify: `workbench/views.py`
- Test: `tests/test_export.py`

**Interfaces:**
- Approval payload contains frozen canonical fields and approval metadata.
- `serialize_approved_payload(document, approval) -> str`
- Export response has no-store, UTF-8 JSON, opaque attachment filename, and successful-download audit.

- [ ] **Step 1: Add failing export tests for stable bytes, provenance, nonapproved 404, role denial, and immutable candidate/payload/audit.**

- [ ] **Step 2: Run `pytest tests/test_export.py -q` and confirm failure.**

- [ ] **Step 3: Add approval provenance fields only as necessary and write approval payload from the canonical frozen result.**

- [ ] **Step 4: Add deterministic export serialization and audit every authorized successful download.**

- [ ] **Step 5: Run export tests.**

Run: `pytest tests/test_export.py -q`

- [ ] **Step 6: Commit.**

```bash
git add workbench/models.py workbench/exporting.py workbench/views.py tests/test_export.py
git commit -m "freeze immutable approved exports"
```

### Task 5: Add Role-Aware Navigation and Status

**Files:**
- Modify: `config/urls.py`
- Modify: `config/settings.py`
- Modify: `workbench/views.py`
- Modify: `workbench/templates/workbench/*.html`
- Test: `tests/test_rbac.py`
- Test: `tests/test_smoke.py`

- [ ] **Step 1: Add failing tests for Clerk-safe paginated status, Analyst/anonymous routing, reviewer queue filters, source/export denials, and logout CSRF.**

- [ ] **Step 2: Run focused RBAC/smoke tests and confirm failure.**

- [ ] **Step 3: Replace hard-coded status with role-appropriate deterministic database queryset and named-route navigation.**

- [ ] **Step 4: Add validated internal login next handling and CSRF logout.**

- [ ] **Step 5: Make ordinary form submission save and explicit review decision POST paths separate.**

- [ ] **Step 6: Run focused tests.**

Run: `pytest tests/test_rbac.py tests/test_smoke.py -q`

- [ ] **Step 7: Commit.**

```bash
git add config/urls.py config/settings.py workbench/views.py workbench/templates/ tests/test_rbac.py tests/test_smoke.py
git commit -m "complete role-aware navigation"
```

### Task 6: Repair Correction Analysis and Benchmarks

**Files:**
- Modify: `workbench/metrics.py`
- Modify: `workbench/views.py`
- Modify: `workbench/templates/workbench/error_analysis.html`
- Modify: `workbench/management/commands/evaluate_extraction.py`
- Test: `tests/test_metrics.py`
- Test: `fixtures/manifest.json`

- [ ] **Step 1: Add hand-computed failing tests for per-field/per-document denominators, UTC boundaries, reason narrowing, N/A, and aggregate field-slot denominator.**

- [ ] **Step 2: Run `pytest tests/test_metrics.py -q` and confirm failure.**

- [ ] **Step 3: Use immutable approval provenance and final-correction records for live analysis.**

- [ ] **Step 4: Correct fixture metrics and split gates with pinned manifests and no held-out tuning.**

- [ ] **Step 5: Run metrics tests and both evaluation splits.**

Run: `pytest tests/test_metrics.py -q && python manage.py generate_fixtures && python manage.py evaluate_extraction --split dev && python manage.py evaluate_extraction --split heldout --output fixtures/heldout-report.json`

- [ ] **Step 6: Commit.**

```bash
git add workbench/metrics.py workbench/views.py workbench/templates/workbench/error_analysis.html workbench/management/commands/evaluate_extraction.py tests/test_metrics.py fixtures/manifest.json
git commit -m "fix correction reports and benchmark gates"
```

### Task 7: Add PostgreSQL Regressions and Browser Journey

**Files:**
- Modify: `tests/test_worker.py`
- Modify: `tests/test_intake.py`
- Modify: `tests/test_review.py`
- Modify: `tests/test_export.py`
- Modify: `tests/test_rbac.py`
- Create: `tests/test_browser.py`
- Modify: `compose.yaml`

- [ ] **Step 1: Add real-PostgreSQL concurrency tests using separate connections/processes and deterministic time control.**

- [ ] **Step 2: Add Chromium journey tests with real web and worker services and synthetic fixtures.**

- [ ] **Step 3: Cover stale-tab and scanned/manual fallback in browser or integration tests.**

- [ ] **Step 4: Run transaction=True suite and browser journey.**

Run: `pytest -q`

- [ ] **Step 5: Fix only scoped regressions revealed by the verification run.**

- [ ] **Step 6: Commit.**

```bash
git add tests compose.yaml
git commit -m "add PostgreSQL and browser regressions"
```

### Task 8: Make CI a Merge Gate

**Files:**
- Modify: `.github/workflows/ci.yml`
- Modify: `Dockerfile`
- Modify: `compose.yaml`
- Modify: `scripts/check_changelog_prefix.py`
- Test: `tests/test_changelog_guard.py`

- [ ] **Step 1: Add failing guard tests for append, rewrite, and deletion.**

- [ ] **Step 2: Add CI migration, PostgreSQL suite, browser, benchmark, and changelog steps.**

- [ ] **Step 3: Ensure web/worker migration ordering avoids concurrent migration and dev dependencies are available.**

- [ ] **Step 4: Publish sanitized synthetic artifacts on failure where practical and least-privilege permissions.**

- [ ] **Step 5: Run CI-equivalent local commands.**

Run: `python manage.py check && python manage.py makemigrations --check --dry-run && pytest -q && python manage.py generate_fixtures && python manage.py evaluate_extraction --split dev && python manage.py evaluate_extraction --split heldout --output fixtures/heldout-report.json`

- [ ] **Step 6: Commit.**

```bash
git add .github/workflows/ci.yml Dockerfile compose.yaml scripts/check_changelog_prefix.py tests/test_changelog_guard.py
git commit -m "make remediation CI a merge gate"
```

### Task 9: Complete Documentation and Append-Only Changelog

**Files:**
- Modify: `README.md`
- Modify: `PLAN.md`
- Modify: `USER-JOURNEY.md`
- Modify: `docs/architecture.md`
- Modify: `docs/review-workflow.md`
- Modify: `docs/evaluation.md`
- Modify: `docs/security-and-privacy.md`
- Modify: `docs/operations.md`
- Modify: `CHANGELOG.md`

- [ ] **Step 1: Preserve existing changelog bytes exactly and append a dated remediation entry.**

- [ ] **Step 2: Update status only against actual commands/results.**

- [ ] **Step 3: Document role matrix, revisions/state, migration ordering, parser limits, benchmark limits, backup/restore, and no mixed-worker rollback.**

- [ ] **Step 4: Write a release runbook that is not executable in this session and marks every human production gate.**

- [ ] **Step 5: Run changelog guard and docs checks.**

Run: `pytest tests/test_changelog_guard.py -q && git diff --check`

- [ ] **Step 6: Commit.**

```bash
git add README.md PLAN.md USER-JOURNEY.md docs CHANGELOG.md
git commit -m "document workflow integrity remediation"
```

### Task 10: Final Evidence and Handoff

**Files:**
- Create or modify: acceptance ledger under draft PR or final handoff
- Verify: all changed files, migrations, and branch history

- [ ] **Step 1: Run clean and populated migration checks plus full supported suite.**

- [ ] **Step 2: Run fixture generation and both evaluation splits, retaining exact counts.**

- [ ] **Step 3: Record implemented/locally verified/GitHub CI/deployed status per acceptance ID.**

- [ ] **Step 4: Report incomplete checks, reconciliation risks, operator actions, and the next human decision.**

- [ ] **Step 5: Do not merge, push, deploy, restart production, or mark release ready.**
