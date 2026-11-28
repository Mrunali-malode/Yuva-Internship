"""Input validation. Returns (clean_data, errors) so routes stay thin."""
import re
from datetime import date

CATEGORIES = ["Food", "Transport", "Housing", "Health", "Entertainment", "Shopping", "Other"]
MAX_AMOUNT = 1_000_000_000
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def is_iso_date(value):
    """True only for real calendar dates written exactly as YYYY-MM-DD.

    date.fromisoformat() alone is too lenient on Python 3.11+ (it also accepts
    forms such as '2026-W03-1'), so the shape is checked with a strict regex first.
    """
    if not isinstance(value, str) or not _ISO_DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate_expense(data):
    errors = {}
    if not isinstance(data, dict):
        return None, {"body": "JSON object required"}

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        errors["title"] = "Title is required"
    elif len(title.strip()) > 100:
        errors["title"] = "Title must be 100 characters or fewer"

    amount = data.get("amount")
    # bool is a subclass of int in Python, so reject it explicitly
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        errors["amount"] = "Amount must be a number"
    elif not 0 < amount <= MAX_AMOUNT:
        errors["amount"] = f"Amount must be greater than 0 and at most {MAX_AMOUNT}"
    elif round(float(amount), 2) <= 0:
        # BUG-01 fix: 0.001 passes the check above but rounds to 0.00 and would
        # violate the database CHECK (amount > 0), causing a 500 error.
        errors["amount"] = "Amount must be at least 0.01"

    category = data.get("category")
    if category not in CATEGORIES:
        errors["category"] = f"Category must be one of: {', '.join(CATEGORIES)}"

    d = data.get("date")
    if not is_iso_date(d):
        errors["date"] = "Date must be in YYYY-MM-DD format"

    if errors:
        return None, errors
    return {"title": title.strip(), "amount": round(float(amount), 2),
            "category": category, "date": d}, None
