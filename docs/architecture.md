# Architecture

The application is a Django modular monolith. PostgreSQL stores users, private documents, jobs, candidate snapshots, review drafts, approvals, corrections and audit events. The web and worker processes share a private PDF volume but PDFs are never mounted as static media.

Documents transition from queued to processing to needs_review and then approved or rejected. Extraction jobs use available/lease/fencing fields and publish immutable snapshots only with a matching fresh lease token.
