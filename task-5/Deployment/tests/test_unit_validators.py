"""UNIT tests: validate_expense() in isolation (no Flask, no database)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.validators import validate_expense, CATEGORIES, MAX_AMOUNT

OK = {"title": "Lunch", "amount": 12.5, "category": "Food", "date": "2026-01-15"}


def check(**over):
    return validate_expense({**OK, **over})


class ValidatorUnitTests(unittest.TestCase):
    def test_valid_input_returns_clean_data(self):
        """Valid input returns cleaned data and no errors"""
        clean, errors = check()
        self.assertIsNone(errors); self.assertEqual(clean, OK)

    def test_title_is_trimmed(self):
        """Title whitespace is trimmed"""
        self.assertEqual(check(title="  Tea ")[0]["title"], "Tea")

    def test_amount_is_rounded_to_2dp(self):
        """Amount is rounded to 2 decimal places"""
        self.assertEqual(check(amount=1.239)[0]["amount"], 1.24)

    def test_integer_amount_accepted(self):
        """Integer amounts are accepted and stored as float"""
        self.assertEqual(check(amount=5)[0]["amount"], 5.0)

    def test_title_length_boundary(self):
        """Title of exactly 100 chars is valid, 101 is rejected"""
        self.assertIsNone(check(title="x" * 100)[1])
        self.assertIn("title", check(title="x" * 101)[1])

    def test_missing_or_blank_title(self):
        """Missing, None, blank and non-string titles are rejected"""
        for t in (None, "", "   ", 123, ["a"]):
            self.assertIn("title", check(title=t)[1], msg=repr(t))

    def test_amount_must_be_positive_number(self):
        """Zero, negative, string, bool, None, NaN and infinity amounts are rejected"""
        for a in (0, -1, "12", True, False, None, float("nan"), float("inf")):
            self.assertIn("amount", check(amount=a)[1], msg=repr(a))

    def test_amount_upper_boundary(self):
        """Amount equal to the maximum is valid, above it is rejected"""
        self.assertIsNone(check(amount=MAX_AMOUNT)[1])
        self.assertIn("amount", check(amount=MAX_AMOUNT + 1)[1])

    def test_category_whitelist_is_case_sensitive(self):
        """Every listed category is valid; unknown or wrong-case ones are rejected"""
        for c in CATEGORIES:
            self.assertIsNone(check(category=c)[1])
        for c in ("food", "Nope", "", None):
            self.assertIn("category", check(category=c)[1], msg=repr(c))

    def test_date_formats(self):
        """Only real YYYY-MM-DD calendar dates are accepted"""
        for d in ("2026-01-15", "2024-02-29"):
            self.assertIsNone(check(date=d)[1], msg=d)
        for d in ("15-01-2026", "2026-13-40", "2026-02-30", "2026-02-29", "", None, 20260115):
            self.assertIn("date", check(date=d)[1], msg=repr(d))

    def test_non_dict_bodies_rejected(self):
        """None, lists and strings are rejected with a body error"""
        for body in (None, [], [1], "text", 5):
            self.assertEqual(validate_expense(body), (None, {"body": "JSON object required"}))

    def test_all_errors_reported_at_once(self):
        """Several invalid fields produce several errors in one response"""
        _, errors = validate_expense({})
        self.assertEqual(set(errors), {"title", "amount", "category", "date"})

    def test_extra_fields_are_ignored(self):
        """Unknown fields (e.g. id, is_admin) never reach the clean output"""
        clean, _ = check(id=99, is_admin=True)
        self.assertEqual(set(clean), {"title", "amount", "category", "date"})


if __name__ == "__main__":
    unittest.main()
