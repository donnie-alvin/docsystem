from workbench.canonical import normalize_money, normalize_date, validate_payload
from workbench.extraction import InvoiceExtractor


def test_money_rejects_float_exponent_and_extra_precision():
    assert normalize_money("100.00") == "100.00"
    assert normalize_money("1,234.50") == "1234.50"
    for value in [100.0, "1e3", "10.000"]:
        assert normalize_money(value) is None


def test_money_grouping_is_strict_and_decimal_comma_abstains():
    assert normalize_money("1,234.56") == "1234.56"
    assert normalize_money("1234.56") == "1234.56"
    for value in ["10,00", "1,2", "12,34.56", "1,234,56", "1,23,456.78", "+100.00", "-1.00", "1.234"]:
        assert normalize_money(value) is None


def test_date_abstains_for_ambiguous_slash_date():
    assert normalize_date("2026-12-18") == "2026-12-18"
    assert normalize_date("12/18/2026") is None


def test_clean_invoice_extracts_all_header_fields():
    text = "\n".join([
        "Supplier: Example Supplies",
        "Invoice No: INV-1042",
        "Invoice Date: 2026-12-18",
        "Due Date: 2027-01-18",
        "Currency: USD",
        "Subtotal: 100.00",
        "Tax/VAT: 15.00",
        "Total: 115.00",
    ])
    snapshot = InvoiceExtractor().extract(text)
    fields = snapshot["fields"]
    assert fields["supplier_name"]["value"] == "Example Supplies"
    assert fields["invoice_number"]["value"] == "INV-1042"
    assert fields["total"]["value"] == "115.00"


def test_two_invoice_numbers_are_ambiguous():
    text = "Invoice No: INV-1042\nInvoice Number: INV-2000"
    snapshot = InvoiceExtractor().extract(text)
    field = snapshot["fields"]["invoice_number"]
    assert field["status"] == "ambiguous"
    assert field["value"] is None
    assert len(field["alternatives"]) >= 2


def test_payload_validation_enforces_arithmetic_and_required_fields():
    payload = {
        "supplier_name": "Example Supplies",
        "invoice_number": "INV-1042",
        "invoice_date": "2026-12-18",
        "due_date": None,
        "currency": "USD",
        "subtotal": "100.00",
        "tax": "15.00",
        "total": "115.00",
    }
    assert validate_payload(payload) == []
    mismatched = dict(payload, total="114.00")
    assert "subtotal and tax must equal total" in validate_payload(mismatched)
