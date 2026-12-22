import json
import subprocess
import sys
import time
import uuid
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from workbench.models import DocumentState, ExtractionJob
from workbench.worker import reclaim_expired


class Command(BaseCommand):
    help = "Run the bounded extraction worker"

    def handle(self, *args, **options):
        while True:
            reclaim_expired()
            claimed = self.claim_job()
            if not claimed:
                time.sleep(1)
                continue
            job, document = claimed
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "workbench.subprocess_extract", document.source_ref],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=True,
                )
                payload = json.loads(result.stdout)
                from workbench.worker import publish_candidate

                publish_candidate(document, job.fencing_token, payload["snapshot"] or {
                    "extractor_version": "rules-1.0.0",
                    "schema_version": "1.0",
                    "fields": {},
                }, payload["reason"])
            except (subprocess.TimeoutExpired, json.JSONDecodeError, subprocess.CalledProcessError):
                self.retry(job)

    def claim_job(self):
        now = timezone.now()
        with transaction.atomic():
            jobs = (
                ExtractionJob.objects.select_for_update(skip_locked=True)
                .filter(available_at__lte=now, lease_expires_at__isnull=True)
                .select_related("document")
                .order_by("available_at")
            )
            job = jobs.first()
            if not job:
                return None
            job.document.state = DocumentState.PROCESSING
            job.document.save(update_fields=["state"])
            job.attempt_count += 1
            job.lease_expires_at = now + timedelta(seconds=90)
            job.fencing_token = uuid.uuid4()
            job.save(update_fields=["attempt_count", "lease_expires_at", "fencing_token"])
            return job, job.document

    def retry(self, job):
        job.refresh_from_db()
        if job.attempt_count >= 3:
            from workbench.worker import publish_candidate

            empty_fields = {}
            for name in ("supplier_name", "invoice_number", "invoice_date", "due_date", "currency", "subtotal", "tax", "total"):
                empty_fields[name] = {"status": "missing", "value": None, "page": None, "snippet": None, "alternatives": []}
            publish_candidate(job.document, job.fencing_token, {
                "extractor_version": "rules-1.0.0",
                "schema_version": "1.0",
                "fields": empty_fields,
            }, "extraction_failed")
            return
        job.available_at = timezone.now() + timedelta(seconds=5 if job.attempt_count == 1 else 30)
        job.lease_expires_at = None
        job.save(update_fields=["available_at", "lease_expires_at"])
