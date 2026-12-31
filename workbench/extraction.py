import re

from workbench.canonical import normalize_money, normalize_date


FIELD_NAMES = (
    "supplier_name",
    "invoice_number",
    "invoice_date",
    "due_date",
    "currency",
    "subtotal",
    "tax",
    "total",
)


class InvoiceExtractor:
    version = "rules-1.0.0"

    def _field(self, status, value=None, page=1, snippet=None, alternatives=None):
        return {
            "status": status,
            "value": value,
            "page": page if status == "extracted" or alternatives else None,
            "snippet": snippet[:240] if snippet else None,
            "alternatives": alternatives or [],
        }

    def extract(self, text, page_text=None):
        pages = page_text or [text]
        fields = {}

        supplier = self._label_values(pages, r"(?:Supplier|Vendor|From)\s*:")
        fields["supplier_name"] = self._unique_text(supplier, 200)

        invoice = self._label_values(pages, r"(?:Invoice\s*(?:No|Number|#)|Invoice\s+Number)\s*:")
        fields["invoice_number"] = self._unique_text(invoice, 200)

        invoice_date = self._label_values(pages, r"Invoice\s*Date\s*:")
        fields["invoice_date"] = self._normalized_values(invoice_date, normalize_date)

        due_date = self._label_values(pages, r"Due\s*Date\s*:")
        fields["due_date"] = self._normalized_values(due_date, normalize_date)

        currency = self._label_values(pages, r"Currency\s*:")
        fields["currency"] = self._currency_values(currency)

        subtotal = self._label_values(pages, r"(?:Sub\s*total|Subtotal)\s*:")
        fields["subtotal"] = self._normalized_values(subtotal, normalize_money)

        tax = self._label_values(pages, r"(?:Tax|VAT)\s*:")
        fields["tax"] = self._normalized_values(tax, normalize_money)

        total = self._label_values(pages, r"(?:Total|Amount\s+Due)\s*:")
        fields["total"] = self._normalized_values(total, normalize_money)

        for name in FIELD_NAMES:
            if name not in fields:
                fields[name] = self._field("missing")
        return {
            "extractor_version": self.version,
            "schema_version": "1.0",
            "fields": fields,
        }

    def _label_values(self, pages, pattern):
        matches = []
        regex = re.compile(pattern, re.IGNORECASE)
        for page_number, page in enumerate(pages, start=1):
            for line in page.splitlines():
                match = regex.search(line)
                if match:
                    if match.start() > 0 and line[match.start() - 1].isalnum():
                        continue
                    value = line[match.end():].strip().strip("| ")
                    if value:
                        matches.append((value, page_number, line.strip()))
        return matches

    def _unique_text(self, matches, limit):
        if not matches:
            return self._field("missing")
        distinct = list(dict.fromkeys(match[0].strip()[:limit] for match in matches if match[0].strip()))
        if len(distinct) == 1:
            value, page, snippet = matches[0]
            return self._field("extracted", value.strip()[:limit], page, snippet)
        alternatives = [
            {"value": value, "page": page, "snippet": snippet[:240]}
            for value, page, snippet in matches
        ]
        return self._field("ambiguous", alternatives=alternatives, snippet=matches[0][2])

    def _normalized_values(self, matches, normalizer):
        if not matches:
            return self._field("missing")
        normalized = []
        unresolved = []
        for value, page, snippet in matches:
            if re.fullmatch(r"\d{1,3},\d{3}", value.strip()) and "." not in value:
                unresolved.append({"value": value.strip(), "page": page, "snippet": snippet[:240]})
                continue
            candidate = normalizer(value)
            if candidate:
                normalized.append((candidate, page, snippet))
        if unresolved and not normalized:
            return self._field(
                "ambiguous",
                alternatives=unresolved,
                snippet=matches[0][2],
                page=matches[0][1],
            )
        if unresolved:
            alternatives = unresolved + [
                {"value": value, "page": page, "snippet": snippet[:240]}
                for value, page, snippet in normalized
            ]
            return self._field(
                "ambiguous",
                alternatives=alternatives,
                snippet=matches[0][2],
                page=matches[0][1],
            )
        if not normalized:
            return self._field("unparseable", snippet=matches[0][2], page=matches[0][1])
        distinct = list(dict.fromkeys(item[0] for item in normalized))
        if len(distinct) == 1:
            value, page, snippet = normalized[0]
            return self._field("extracted", value, page, snippet)
        alternatives = [
            {"value": value, "page": page, "snippet": snippet[:240]}
            for value, page, snippet in normalized
        ]
        return self._field("ambiguous", alternatives=alternatives, snippet=normalized[0][2])

    def _currency_values(self, matches):
        if not matches:
            return self._field("missing")
        normalized = []
        for value, page, snippet in matches:
            token = value.strip().upper()
            if token in ("USD", "ZAR"):
                normalized.append((token, page, snippet))
        if not normalized:
            return self._field("unparseable", snippet=matches[0][2], page=matches[0][1])
        distinct = list(dict.fromkeys(item[0] for item in normalized))
        if len(distinct) == 1:
            value, page, snippet = normalized[0]
            return self._field("extracted", value, page, snippet)
        alternatives = [
            {"value": value, "page": page, "snippet": snippet[:240]}
            for value, page, snippet in normalized
        ]
        return self._field("ambiguous", alternatives=alternatives, snippet=normalized[0][2])
