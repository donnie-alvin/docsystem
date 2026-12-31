import json
import subprocess
import sys
import time

from django.core.management.base import BaseCommand

from workbench.models import Document
from workbench.worker import (
    claim_next_job,
    finalize_failed_claim,
    publish_candidate,
    reclaim_expired,
    retry_claim,
    validate_worker_payload,
)


class Command(BaseCommand):
    help = "Run the bounded extraction worker"

    def handle(self, *args, **options):
        while True:
            reclaim_expired()
            claimed = claim_next_job()
            if not claimed:
                time.sleep(1)
                continue
            document = Document.objects.filter(pk=claimed.document_id).first()
            if document is None:
                continue
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "workbench.subprocess_extract", document.source_ref],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=True,
                )
                payload = json.loads(result.stdout)
                if not validate_worker_payload(payload):
                    raise json.JSONDecodeError("invalid worker payload", result.stdout, 0)
                snapshot = payload["snapshot"]
                if payload["reason"] == "no_text":
                    snapshot = {
                        "extractor_version": payload.get("extractor_version", "rules-1.0.0"),
                        "schema_version": "1.0",
                        "fields": {
                            name: {
                                "status": "missing",
                                "value": None,
                                "page": None,
                                "snippet": None,
                                "alternatives": [],
                            }
                            for name in (
                                "supplier_name", "invoice_number", "invoice_date", "due_date",
                                "currency", "subtotal", "tax", "total",
                            )
                        },
                    }
                publish_candidate(claimed.document_id, claimed.fencing_token, snapshot, payload["reason"])
            except (subprocess.TimeoutExpired, json.JSONDecodeError, subprocess.CalledProcessError):
                from django.utils import timezone
                from datetime import timedelta
                from workbench.models import ExtractionJob

                job = ExtractionJob.objects.filter(pk=claimed.job_id).first()
                if job is None:
                    continue
                if job.attempt_count >= 3:
                    finalize_failed_claim(claimed, "extraction_failed")
                else:
                    retry_claim(
                        claimed,
                        timezone.now() + timedelta(seconds=5 if job.attempt_count == 1 else 30),
                    )
