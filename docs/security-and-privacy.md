# Security and privacy

Private routes require Django session authentication and server-side role checks. PDFs are stored outside static media and returned only through authenticated routes with no-store and nosniff headers. PDF parsing is not sanitization: production PDF isolation, file scanning and sandboxing remain required.

Exported approved JSON is sensitive business data. Database administrators and operators retain privileged access; application audit rows are append-oriented but are not a tamper-proof ledger.
