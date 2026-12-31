import json
import sys
from io import BytesIO

from pypdf import PdfReader

from workbench.extraction import InvoiceExtractor


def main():
    path = sys.argv[1]
    reader = PdfReader(path)
    if reader.is_encrypted:
        print(json.dumps({"reason": "encrypted_pdf", "snapshot": None}))
        return
    page_text = []
    for page in reader.pages:
        try:
            page_text.append(page.extract_text() or "")
        except Exception:
            page_text.append("")
    text = "\n".join(page_text)
    snapshot = InvoiceExtractor().extract(text, page_text)
    reason = "no_text" if not text.strip() else None
    print(json.dumps({
        "reason": reason,
        "snapshot": snapshot if reason is None else None,
        "extractor_version": snapshot["extractor_version"],
    }))


if __name__ == "__main__":
    main()
