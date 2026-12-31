# Docsystem Workflow Integrity Remediation Design

## Intent

Remediate the existing Django 5.2/PostgreSQL document workbench without changing its one-organization scope or adding new product features. The repair makes extraction lifecycle writes finite and fenced, review decisions atomic and revision-safe, exports immutable and authorized, PDF/intake processing bounded, navigation role-safe, reporting correct, and CI able to enforce the stated evidence.

## Goals

- Complete or safely fail each extraction job exactly once while preserving terminal document and approval state.
- Fence claims and stale handlers at job, document, lease, and immutable token boundaries.
- Make review drafts and decisions revision-safe under PostgreSQL row locks.
- Preserve immutable approval payloads and deterministic, authorized JSON exports.
- Normalize all eight canonical fields with one validator and distinguish missing, ambiguous, and unparseable evidence.
- Make `/documents/`, queue, detail, upload, export, and analytics navigation role-appropriate.
- Replace live report double-counting and enforce the separate synthetic held-out benchmark.
- Add PostgreSQL concurrency, browser, migration, benchmark, and append-only changelog CI gates.
- Leave the repository on a repair branch with staged commits and a factual handoff; do not merge or deploy.

## Non-goals

- OCR, hosted inference, multi-tenancy, billing, ERP integration, payment, or a new frontend framework.
- Modifying production, DNS, Nginx, certificates, releases, secrets, branch rules, or hosting settings.
- Using live or real invoice data in tests, screenshots, logs, or PR evidence.
- Claiming a historical legacy approval/export is reconstructable when its provenance is absent.

## Anti-goals

- Silently requeueing terminal or disputed legacy documents.
- Rewriting candidate, correction, approval, or export state from the worker.
- Letting stale workers increment attempts, refresh leases, or publish fallback data.
- Rendering untrusted source snippets as HTML.
- Reporting live correction activity as extraction accuracy.

## Constraints

- Preserve Python 3.12, Django 5.2, PostgreSQL, server-rendered templates, pypdf, and local PDF processing unless a compatible existing change exists.
- Use exact byte digests and one organization per deployment.
- Keep review and approval state within PostgreSQL transactions; parse PDFs outside database locks.
- Use 10 MiB/25-page upload bounds, 30-second extraction timeout, 90-second lease, and three total claims with 5-second and 30-second retry delays.
- Keep extraction candidate and reviewer draft/correction data separate.
- Use canonical schema 1.0 for current approvals and retain recoverable extractor versions in approval provenance.
- Ordinary application paths cannot modify approved payloads, published candidates, or audit events.

## Approaches

### Worker lifecycle

1. **Patch individual functions only:** rejected because existing tests show stale-token and atomicity gaps, and later work would remain vulnerable to inconsistent transaction ordering.
2. **Replace worker state machine and migration contract:** selected. Add explicit job completion and outcome fields, lock every claim/publish/retry/finalize path, and centralize attempt/retry/fallback policy.

The worker will claim jobs in one PostgreSQL transaction with `select_for_update(skip_locked=True)`, ordering `available_at, id`, eligibility checks, a new UUID token, and exactly-one attempt increment. Execution receives only the immutable `(job_id, document_id, fencing_token)` claim identity. Publish, retry, expiry recovery, and fallback re-lock document/job in a consistent order and revalidate state, token, and lease. A valid no-text result is not retried. The third exhausted claim produces one fallback snapshot and one `extraction_failed` outcome.

### Review and export

1. **Continue using ad hoc POST handlers:** rejected because revision checks, bound form errors, normalized values, and immutable provenance are currently split and easy to bypass.
2. **Use bound Django forms plus transaction-held review services:** selected. Render canonical fields and per-field reasons from one form contract, lock the document/draft in every mutation, and create approval/correction/export event records together.

Draft saves increment the document revision only on accepted writes and record the actor. Approval and rejection increment exactly once and reject stale/nonreviewable writes. Candidate values remain read-only. Approval payloads freeze canonical fields, reviewer, UTC time, decision revision, schema version, and recoverable candidate/extractor versions.

### PDF and extraction

1. **Keep parser behavior in the Django process:** rejected by the brief's bounded-parser requirement and recovery risks.
2. **Keep synchronous intake checks but move parser extraction through a resource-bounded subprocess adapter:** selected. Preserve existing workflow while bounding time, output, and memory, and document isolation limitations rather than claiming a sandbox guarantee.

One canonical validator will serve extraction, review, and export normalization. Monetary and date failures remain explicit status or field errors rather than fabricated values.

### Reporting and benchmark

1. **Derive report cohorts from mutable candidate/snapshot fields:** rejected because provenance can change and does not represent the approved decision cohort.
2. **Use immutable approval payload provenance plus a separate labelled fixture evaluator:** selected. Live correction rates use approved records and approved-at UTC/extractor-version cohorts. Fixture evaluation reports all-fixture and clean-text cohorts without mixing them into live review rates.

## Key Parts

- `workbench/models.py`: additive job completion/outcome and approval provenance fields, plus narrowly constrained migration compatibility.
- `workbench/worker.py` and `workbench/management/commands/run_extraction_worker.py`: claim, expiry, retry, fallback, and publish state machine.
- `workbench/canonical.py`, `workbench/extraction.py`, `workbench/subprocess_extract.py`: canonical normalization and evidence-preserving abstention.
- `workbench/intake.py`, `workbench/storage.py`: bounded exact-byte intake and private storage behavior.
- `workbench/forms.py`, `workbench/review.py`, `workbench/views.py`, review templates: bound form rendering and atomic revisions.
- `workbench/exporting.py`: deterministic write-once approval payload serialization and authorized download behavior.
- `config/urls.py`, `config/settings.py`, templates: named role-aware navigation and home behavior.
- `workbench/metrics.py`, evaluation command, report view/template: field correction and benchmark semantics.
- migrations and tests: additive rollout, PostgreSQL concurrency, browser journey, and migration/CI evidence.
- `.github/workflows/ci.yml`: PostgreSQL migrations/tests, fixtures/evaluation gates, browser journey, and changelog guard.
- README, PLAN, journey, docs, changelog, and operations runbook: factual evidence and release boundaries.

## Migration and Rollback

Rollout is additive and requires old workers to be quiesced before migration. The migration first adds nullable completion/provenance fields and data reconciliation support. It must mark only unambiguous review-ready/terminal jobs completed, leave contradictory states untouched and prevent automatic reprocessing. Legacy rows with approval plus processing, or processing with a candidate, require a read-only reconciliation report and owner-authorized repair. No old worker should be run against the migrated data as a rollback.

The implementation will document exact migration ordering and which historical versions cannot be recovered exactly. A release rollback is not considered safe solely because schema migrations are reversible: the operator must use the owner-approved backup/restore or forward-fix runbook.

## Verification

Work is reviewable by stage and commits will isolate:

1. worker lifecycle and migration reconciliation;
2. canonical/extraction/intake behavior;
3. review/export/report/navigation behavior;
4. PostgreSQL, browser and benchmark coverage;
5. CI and documentation/release handoff.

The acceptance ledger must distinguish implementation, local verification, GitHub CI, and deployment. Final success requires local and CI evidence plus human production prerequisites; this session will not merge, deploy, or authorize real-invoice processing.
