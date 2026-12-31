# Document Extraction Workbench

**Status: implemented reference baseline.** The Django/PostgreSQL application, worker, review workflow, fixture generator and held-out evaluation command exist and have local test evidence. PostgreSQL integration and production deployment remain to be rehearsed in a managed environment.

The workbench converts supplier invoice PDFs into reviewed, structured accounts-payable data. It preserves what the extractor proposed, what a reviewer changed, and what was ultimately approved. It does **not** pay invoices or automatically approve records.

## Start here

- [Delivery plan](PLAN.md) — five stages, deliverables, ownership and exit gates.
- [User journey](USER-JOURNEY.md) — normal flow, correction example and exception paths.
- [Implementation prompt](IMPLEMENTATION-PROMPT.md) — paste the entire file into a coding agent once.
- [Changelog](CHANGELOG.md) — append-only project history.

## What the implementation will include

- Authenticated invoice intake with file validation, duplicate detection and status tracking.
- Background extraction of invoice header fields with page-level evidence and explicit abstention.
- Manual handling of scanned and failed extractions when the source PDF is valid.
- Human review with correction reasons, stale-edit protection, explicit approval and immutable export snapshots.
- A reviewed-data correction dashboard and a separate, labelled fixture benchmark.

**Not in MVP:** OCR, line items, multi-tenant SaaS, SSO, vendor/PO matching, payment, live ERP sync, or hands-off approval. The reference workflow is for one organization. Use synthetic data until deployment controls are approved.

## Architecture and data flow

```text
Authenticated upload → private PDF store + PostgreSQL job
    → extraction worker → candidate snapshot + evidence
    → human review → immutable approved snapshot → authenticated JSON download
                            ↘ audit and correction events → error analysis
Synthetic labelled fixtures → separate evaluation CLI → benchmark report
```

**Stack:** Python 3.12, Django 5.2, PostgreSQL, server-rendered templates, pypdf, pytest, Docker Compose. The web and worker processes share private document storage; PostgreSQL persists jobs, review state, and audit records. The extractor runs locally and does not send invoices to a model API. A future adapter must satisfy the same evidence, abstention and review contract.

### Roles

| Role | Responsibilities |
|---|---|
| Clerk | Upload invoices, view organization intake metadata and status. |
| Reviewer | Open source documents, save corrections, approve or reject, download approved JSON. |
| Analyst | View aggregated error reports without invoice values or source PDF access. |
| Admin | Manage local users and roles; perform Clerk, Reviewer and Analyst actions. |

### Field contract

| Field | Required for approval? | Format |
|---|---|---|
| `supplier_name`, `invoice_number` | Yes | Non-empty strings |
| `invoice_date` | Yes | ISO date `YYYY-MM-DD` |
| `due_date` | No | ISO date or null |
| `currency` | Yes | `USD` or `ZAR` |
| `subtotal`, `tax` | No; both or neither | Decimal strings, exactly two fractional digits, or null |
| `total` | Yes | Positive decimal string, exactly two fractional digits |

If present, the due date cannot precede the invoice date. If subtotal and tax are supplied, they must reconcile exactly with total. Missing, ambiguous and unparseable values are distinct from an extracted zero. See the implementation prompt for the authoritative data, state and access contracts.

## Local quickstart (target)

**Prerequisites:** Docker Engine/Desktop with Compose v2, a shell, and local access to port 8000. Do not run demo seed accounts in production.

```bash
cp .env.example .env
# Set SECRET_KEY and DEMO_PASSWORD for local use; see .env.example.
docker compose up --build -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py generate_fixtures
```

Open `http://localhost:8000/`. Demo usernames are `clerk`, `reviewer`, `analyst`, and `admin`, using the local `DEMO_PASSWORD`. The fixture generator writes deterministic synthetic PDFs and a manifest under `fixtures/`; use the bind-mounted `fixtures/pdfs/` folder to select a fixture in the browser. Ports, keys, database configuration, private storage, upload/job limits and demo switches are documented in `.env.example`; real secrets do not belong in the repository.

## Run the demo

1. Sign in as `clerk` and upload `fixtures/pdfs/correction-example.pdf`. Check the receipt and review-ready status; upload it again to see duplicate handling.
2. Sign in as `reviewer`, open the item, inspect the cited evidence and source, set the invoice number to `INV-1042`, choose `ambiguous_source`, and approve.
3. Download the approved JSON; check that `invoice_number` is `INV-1042` and the total is `"115.00"`.
4. Sign in as `analyst`; confirm the correction appears without invoice contents, and compare it with the separately identified fixture benchmark.
5. Upload the scanned fixture and verify that it asks for manual entry rather than inventing data.

## Test and evaluate (target)

```bash
docker compose exec web pytest -q
docker compose exec web python manage.py evaluate_extraction --split dev
docker compose exec web python manage.py evaluate_extraction --split heldout --output fixtures/heldout-report.json
```

CI checks migrations, access controls, extraction, job recovery, concurrent review, export rules, metric calculations, held-out fixture targets, and changelog history. Benchmark accuracy applies only to the labelled fixture set. Live correction rate is not accuracy: its denominator is limited to reviewed outcomes in the selected filters.

## Operations and troubleshooting

| Symptom | First check |
|---|---|
| Web app fails to start | Run `docker compose ps` and `docker compose logs web db`; verify the database is ready and migrations ran. |
| Item stays queued | Run `docker compose logs worker`; check database connectivity and that worker and web share the same private storage. |
| No text or failed extraction | If the source is valid, open it as Reviewer and transcribe from the source. Never guess missing values. |
| Approval fails | Check required fields, date ordering, currency, exact decimal arithmetic and whether the draft became stale. |
| Export is missing | Only an approved record can be downloaded, by Reviewer/Admin. Check role and current state. |
| Report denominator is zero | Change filters or review more items. A zero denominator is shown as N/A, never 0%. |

For deployment, require HTTPS, managed secrets, production Django settings, verified access provisioning, backups of database **and** private PDFs, restore rehearsal, monitoring, and an approved retention/deletion policy. Approved exports contain business data; handle them as sensitive. Local demo storage is not a production retention solution. Do not wipe demo volumes unless you intend to lose their contents.

## Documentation suite to establish

| Page | Purpose |
|---|---|
| `docs/INDEX.md` | Navigation and links to all documentation. |
| `docs/architecture.md` | Data model, state transitions, worker lease, and storage boundaries. |
| `docs/review-workflow.md` | Role-specific walkthrough, correction reasons and exception handling. |
| `docs/evaluation.md` | Fixture generation, split manifest, formulas, results and limitations. |
| `docs/security-and-privacy.md` | Access matrix, file isolation, privacy, deployment controls and known risks. |
| `docs/operations.md` | Setup, health checks, recovery, logging, backup and restore guidance. |
| `CONTRIBUTING.md` | Development commands, fixture changes, documentation expectations and changelog rule. |

## Changelog, contributions and ownership

Append new dated entries at the **bottom** of [CHANGELOG.md](CHANGELOG.md). Never reorder, amend or delete a prior entry; append a correction that references it. Describe changes and report only verification actually performed. Breaking export changes require a schema version bump and worked example. Do not assume a licence or redistribution rights until the project owner chooses a licence.
