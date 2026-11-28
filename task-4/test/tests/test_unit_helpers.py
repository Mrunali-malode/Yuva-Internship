"""UNIT tests for small helpers: date checking and amount rounding."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.validators import is_iso_date, validate_expense

OK = {"title": "T", "amount": 1, "category": "Food", "date": "2026-01-15"}


class DateHelperUnitTests(unittest.TestCase):
    def test_is_iso_date_accepts_real_dates(self):
        """is_iso_date accepts normal and leap-day dates"""
        for d in ("2026-01-15", "2024-02-29", "1999-12-31"):
            self.assertTrue(is_iso_date(d), msg=d)

    def test_is_iso_date_rejects_other_shapes(self):
        """is_iso_date rejects week dates, compact dates, whitespace, wrong types"""
        for d in ("2026-W03-1", "20260115", "2026-1-5", " 2026-01-15", "2026-01-15\n",
                  "2026-02-30", "", None, 2026, "٢٠٢٦-٠١-١٥"):
            self.assertFalse(is_iso_date(d), msg=repr(d))


class AmountRoundingUnitTests(unittest.TestCase):
    def test_amounts_that_round_to_zero_rejected(self):
        """0.001 and 0.004 round to 0.00 and are rejected with an amount error"""
        for a in (0.001, 0.004, 1e-9):
            self.assertIn("amount", validate_expense({**OK, "amount": a})[1], msg=repr(a))

    def test_amounts_rounding_to_a_cent_accepted(self):
        """0.01 and 0.0149 are accepted and stored as 0.01"""
        for a in (0.01, 0.0149):
            self.assertEqual(validate_expense({**OK, "amount": a})[0]["amount"], 0.01)


if __name__ == "__main__":
    unittest.main()
