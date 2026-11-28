"""Input validation. Returns (clean_data, errors) so routes stay thin."""
from datetime import date

CATEGORIES = ["Food", "Transport", "Housing", "Health", "Entertainment", "Shopping", "Other"]
MAX_AMOUNT = 1_000_000_000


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

    category = data.get("category")
    if category not in CATEGORIES:
        errors["category"] = f"Category must be one of: {', '.join(CATEGORIES)}"

    d = data.get("date")
    try:
        date.fromisoformat(d)
        if len(d) != 10:
            raise ValueError
    except (TypeError, ValueError):
        errors["date"] = "Date must be in YYYY-MM-DD format"

    if errors:
        return None, errors
    return {"title": title.strip(), "amount": round(float(amount), 2),
            "category": category, "date": d}, None
