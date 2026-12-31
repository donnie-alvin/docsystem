import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from reportlab.pdfgen import canvas


class Command(BaseCommand):
    help = "Generate deterministic synthetic invoice fixtures"

    def handle(self, *args, **options):
        root = settings.BASE_DIR / "fixtures"
        pdf_dir = root / "pdfs"
        pdf_dir.mkdir(parents=True, exist_ok=True)
        manifest = {"extractor_version": "rules-1.0.0", "fixtures": []}

        for index in range(24):
            split = "dev" if index < 12 else "heldout"
            fixture_id = f"{split}-{index % 12 + 1:02d}"
            invoice_number = f"INV-{1000 + index}"
            if index == 10:
                lines = [
                    "Invoice No: INV-1042",
                    "Invoice Number: INV-2000",
                    "Supplier: Example Supplies",
                    "Invoice Date: 2026-12-18",
                    "Currency: USD",
                    "Subtotal: 100.00",
                    "Tax/VAT: 15.00",
                    "Total: 115.00",
                ]
                scenario = "ambiguous_invoice_number"
                expected_invoice = "INV-1042"
            elif index == 11:
                lines = [
                    "Supplier: Example Supplies",
                    "Invoice No: INV-1042",
                    "Invoice Date: 2026-12-18",
                    "Currency: USD",
                    "Subtotal: 100.00",
                    "Tax/VAT: 15.00",
                    "Total: 115.00",
                ]
                scenario = "correction_example"
                expected_invoice = "INV-1042"
            elif index == 23:
                lines = ["Scanned invoice source - content readable by reviewer"]
                scenario = "scanned_no_text"
                expected_invoice = None
            else:
                supplier = f"Supplier {index + 1}"
                lines = [
                    f"Supplier: {supplier}",
                    f"Invoice No: {invoice_number}",
                    f"Invoice Date: 2026-{(index % 12) + 1:02d}-10",
                    "Currency: USD",
                    f"Subtotal: {100 + index}.00",
                    "Tax/VAT: 15.00",
                    f"Total: {115 + index}.00",
                ]
                scenario = "clean_text"
                expected_invoice = invoice_number

            pdf_path = pdf_dir / f"{fixture_id}.pdf"
            pdf = canvas.Canvas(str(pdf_path))
            for line_index, line in enumerate(lines):
                pdf.drawString(72, 720 - line_index * 24, line)
            pdf.showPage()
            pdf.save()

            if index == 10:
                (pdf_dir / "correction-example.pdf").write_bytes(pdf_path.read_bytes())

            clean_text = scenario == "clean_text"
            manifest["fixtures"].append({
                "fixture_id": fixture_id,
                "split": split,
                "pdf_path": str(pdf_path.relative_to(root)),
                "scenario": scenario,
                "clean_text": clean_text,
                "expected": {
                    "supplier_name": "Example Supplies" if index in (10, 11) else (lines[0].split(": ", 1)[1] if lines[0].startswith("Supplier:") else None),
                    "invoice_number": expected_invoice,
                    "invoice_date": None if index == 23 else f"2026-{(index % 12) + 1:02d}-10",
                    "due_date": None,
                    "currency": None if index == 23 else "USD",
                    "subtotal": None if index == 23 else ("100.00" if index in (10, 11) else f"{100 + index}.00"),
                    "tax": None if index == 23 else ("15.00" if index in (10, 11) else "15.00"),
                    "total": None if index == 23 else ("115.00" if index in (10, 11) else f"{115 + index}.00"),
                },
            })

        (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS("Generated 24 synthetic fixtures"))
