import re
from decimal import Decimal, InvalidOperation
from datetime import date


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


def normalize_money(value):
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 200:
        return None
    if not re.fullmatch(r"[0-9][0-9,.]*", text):
        return None
    if "," in text:
        if not re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?", text):
            return None
        text = text.replace(",", "")
    elif not re.fullmatch(r"\d+(?:\.\d{1,2})?", text):
        return None
    integer_part = text.split(".", 1)[0]
    if len(integer_part) > 18:
        return None
    try:
        amount = Decimal(text)
    except (InvalidOperation, ValueError):
        return None
    if amount.is_signed() or not amount.is_finite():
        return None
    return f"{amount:.2f}"


def normalize_date(value):
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return None
    try:
        date.fromisoformat(text)
    except ValueError:
        return None
    return text


def validate_payload(payload):
    errors = []
    if not isinstance(payload, dict):
        return ["Invalid payload"]
    for field in ("supplier_name", "invoice_number"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > 200:
            errors.append(f"{field} is required")
    invoice_date = normalize_date(payload.get("invoice_date"))
    if not invoice_date:
        errors.append("invoice_date must be YYYY-MM-DD")
    due_date = payload.get("due_date")
    if due_date is not None:
        due_date = normalize_date(due_date)
        if not due_date:
            errors.append("due_date must be YYYY-MM-DD")
        elif invoice_date and due_date < invoice_date:
            errors.append("due_date must not precede invoice_date")
    currency = payload.get("currency")
    if currency not in ("USD", "ZAR"):
        errors.append("currency must be USD or ZAR")
    for field in ("subtotal", "tax", "total"):
        value = payload.get(field)
        normalized = normalize_money(value) if isinstance(value, str) else None
        if field == "total":
            if normalized is None or Decimal(normalized) <= 0:
                errors.append("total must be greater than zero")
        elif value is not None and normalized is None:
            errors.append(f"{field} must use a valid two-place decimal")
    subtotal = payload.get("subtotal")
    tax = payload.get("tax")
    if (subtotal is None) != (tax is None):
        errors.append("subtotal and tax must appear together")
    if subtotal is not None and tax is not None:
        total = payload.get("total")
        normalized = [normalize_money(v) for v in (subtotal, tax, total)]
        if all(normalized) and Decimal(normalized[0]) + Decimal(normalized[1]) != Decimal(normalized[2]):
            errors.append("subtotal and tax must equal total")
    return errors
