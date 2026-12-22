# Delivery plan — Document Extraction Workbench

## Project baseline

Build an accounts-payable intake workbench that extracts invoice header fields from digital PDFs, routes every invoice through human review, and uses corrections and labelled fixtures to show where extraction goes wrong. The output is an approved JSON record for a downstream system, not a payment instruction. MVP runs in a single organization; use synthetic data for demonstrations. Initial scope excludes OCR, line items, purchase-order matching, payment, ERP integration, and automated approval. Scanned, ambiguous, or failed extractions can enter manual review when the source itself is valid and readable by a person. Encrypted or malformed files are rejected.

**Execution order:** Foundation → Extraction → Review → Evaluation → Release. Suggested planning baseline: five working days for one experienced full-stack engineer with a reviewer available, subject to environment readiness. Treat the number as a planning estimate, not a commitment.

| ID | Stage | Suggested day | Accountable role | Dependency | Evidence | Status |
|---|---|---:|---|---|---|---|
| S1 | Foundation | 1 | Implementer | — | Clean migrations and local smoke/intake/RBAC tests | Implemented, verification partial |
| S2 | Extraction | 2 | Implementer | S1 | 24 fixtures and worker/extractor unit tests | Implemented, held-out gate pass |
| S3 | Review | 3 | Implementer + AP reviewer | S2 | Review model/tests and stable export tests | Implemented, AP rehearsal pending |
| S4 | Evaluation | 4 | QA + AP reviewer | S3 | Hand metrics and held-out report | Implemented, held-out gate pass |
| S5 | Release | 5 | Release owner | S4 | CI configuration and documentation; clean Compose rehearsal pending | In progress |

## S1 · Foundation
**Objective:** Establish a reproducible app and a private document intake boundary.
1. Scaffold Django, PostgreSQL, the worker process, tests, and the docs tree.
2. Implement login, roles, private PDF storage, upload validation, a status list, and digest-based duplicate handling.
3. Provide deterministic synthetic fixtures and demo accounts through a local seed command.
**Deliverables:** Compose stack, migrations, authenticated intake, seed and fixture manifest.  
**Exit gate:** From a clean checkout, intake tests prove valid upload, duplicate handling, rejected malformed/encrypted files, and denied unauthorized document access.

## S2 · Extraction
**Objective:** Capture useful fields without inventing missing values.
1. Implement the versioned field schema, deterministic rules, normalization, and provenance.
2. Run extraction with leased jobs, bounded retries, recoverable worker failures, and manual fallback.
3. Check representative cases: clean, ambiguous, missing, total mismatch, and scanned.
**Deliverables:** Worker, extraction adapter, immutable candidate snapshots, representative tests.  
**Exit gate:** Every valid input reaches review or an observable in-progress state; bad inputs fail safely. Benchmark tests demonstrate correct abstention for ambiguity, with no unsupported value presented as extracted.

## S3 · Human review
**Objective:** Let reviewers correct and explicitly approve a record while preserving evidence and edits.
1. Add source access, evidence, validation, correction reasons, and exception flags to the review interface.
2. Save drafts, reject with reason, or approve and freeze a validated snapshot.
3. Add authenticated export, event history, and stale-edit protection.
**Deliverables:** Review queue, details page, audit trail, JSON export.  
**Exit gate:** An AP reviewer can complete clean and exception paths; automated tests prove approval is explicit, export is approval-only, and concurrent edits cannot silently overwrite each other.

## S4 · Error analysis
**Objective:** Measure empirical quality without confusing review activity with benchmark accuracy.
1. Label deterministic fixtures and version a development/held-out split.
2. Build field-level benchmark metrics and a separate reviewed-production correction report with clear denominators.
3. Display the most common error types, and show concrete fixture examples with expected versus extracted values.
**Deliverables:** Evaluation CLI, labelled fixtures, error-analysis screen, baseline report.  
**Exit gate:** Hand-computed metric tests pass; held-out results meet the implementation prompt’s targets or are explicitly reported as a release blocker. Reviewed-data reports disclose their scope and selection bias.

## S5 · Documentation and release rehearsal
**Objective:** Make the demo independently reproducible and leave a clear operating boundary.
1. Verify every setup, demo, test and evaluation command from a clean checkout.
2. Complete the README, architecture, review workflow, evaluation, privacy and operations pages; append rather than rewrite changelog entries.
3. Run CI and rehearse both the happy path and crash recovery before recording the results.
**Deliverables:** Documentation suite, CI, reproducible demo, known limitations.  
**Exit gate:** Another person can start the stack, upload a fixture, approve and export it, inspect error analysis, and locate operational limitations without assistance. The README must not describe target features as shipped until verified.
