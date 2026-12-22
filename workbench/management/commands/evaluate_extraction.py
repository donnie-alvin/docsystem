import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from pypdf import PdfReader

from workbench.extraction import InvoiceExtractor
from workbench.metrics import document_exact_match, field_metrics


class Command(BaseCommand):
    help = "Evaluate the real extractor against a synthetic split"

    def add_arguments(self, parser):
        parser.add_argument("--split", choices=["dev", "heldout"], required=True)
        parser.add_argument("--output", type=str)

    def handle(self, *args, **options):
        root = settings.BASE_DIR / "fixtures"
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        entries = [item for item in manifest["fixtures"] if item["split"] == options["split"]]
        if not entries:
            raise CommandError("No fixtures for split")

        extractor = InvoiceExtractor()
        predictions = {name: [] for name in (
            "supplier_name", "invoice_number", "invoice_date", "due_date",
            "currency", "subtotal", "tax", "total",
        )}
        labels = {name: [] for name in predictions}
        exact_matches = 0
        clean_entries = [item for item in entries if item["clean_text"]]
        clean_exact_matches = 0

        for item in entries:
            reader = PdfReader(root / item["pdf_path"])
            page_text = [page.extract_text() or "" for page in reader.pages]
            snapshot = extractor.extract("\n".join(page_text), page_text)
            for name in predictions:
                predictions[name].append(snapshot["fields"][name]["value"])
                labels[name].append(item["expected"][name])
            if document_exact_match(item["expected"], {name: snapshot["fields"][name]["value"] for name in predictions}):
                exact_matches += 1
            if item["clean_text"] and document_exact_match(item["expected"], {name: snapshot["fields"][name]["value"] for name in predictions}):
                clean_exact_matches += 1

        field_summary = {name: field_metrics(predictions[name], labels[name]) for name in predictions}
        required = ("supplier_name", "invoice_number", "invoice_date", "currency", "total")
        required_tp = sum(field_summary[name]["tp"] for name in required)
        required_fp = sum(field_summary[name]["fp"] for name in required)
        required_fn = sum(field_summary[name]["fn"] for name in required)
        micro_precision = required_tp / (required_tp + required_fp) if required_tp + required_fp else None
        micro_recall = required_tp / (required_tp + required_fn) if required_tp + required_fn else None

        report = {
            "split": options["split"],
            "extractor_version": manifest["extractor_version"],
            "fixture_count": len(entries),
            "fields": field_summary,
            "required_field_micro": {
                "precision": micro_precision,
                "recall": micro_recall,
            },
            "document_exact_match": exact_matches / len(entries),
            "clean_text": {
                "fixture_count": len(clean_entries),
                "document_exact_match": clean_exact_matches / len(clean_entries) if clean_entries else None,
            },
        }
        self.stdout.write(json.dumps(report, indent=2))
        if options["output"]:
            Path(options["output"]).write_text(json.dumps(report, indent=2), encoding="utf-8")
        if options["split"] == "heldout":
            gates = micro_precision is not None and micro_precision >= 0.95 and micro_recall is not None and micro_recall >= 0.90
            self.stdout.write(self.style.SUCCESS("HELDOUT_GATE_PASS" if gates else "HELDOUT_GATE_FAIL"))
