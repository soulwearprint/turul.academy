"""python3 -m unittest discover -s backend/tests   (stdlib only)"""
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core.age import age_on, validate_birth_date  # noqa: E402

TODAY = date(2026, 12, 26)


class AgeTests(unittest.TestCase):
    def test_age_counts_from_the_first_of_the_birth_month(self):
        self.assertEqual(age_on(TODAY, 2010, 12), 16)   # December: already counted this month
        self.assertEqual(age_on(TODAY, 2010, 1), 16)
        self.assertEqual(age_on(date(2026, 3, 1), 2010, 3), 16)
        self.assertEqual(age_on(date(2026, 2, 28), 2010, 3), 15)

    def test_year_only_threshold_was_wrong_at_the_edges(self):
        # born in a December that has not come yet this year: still 12 in early 2026
        self.assertEqual(age_on(date(2026, 6, 1), 2013, 12), 12)


class ValidateTests(unittest.TestCase):
    def test_ok(self):
        self.assertIsNone(validate_birth_date(TODAY, 2011, 5, None))
        self.assertIsNone(validate_birth_date(TODAY, 2016, 5, "szulo@example.org"))

    def test_under_13_needs_a_parent_email(self):
        self.assertIn("Parent email", validate_birth_date(TODAY, 2016, 5, None))
        self.assertIn("Parent email", validate_birth_date(TODAY, 2016, 5, "   "))
        self.assertIsNone(validate_birth_date(TODAY, 2013, 12, None))   # turns 13 this month

    def test_exactly_13_this_month_needs_no_parent_email(self):
        self.assertIsNone(validate_birth_date(TODAY, 2013, 12, None))
        self.assertIn("Parent email", validate_birth_date(date(2026, 11, 30), 2013, 12, None))

    def test_bad_input(self):
        self.assertIn("between 1 and 12", validate_birth_date(TODAY, 2011, 0, None))
        self.assertIn("between 1 and 12", validate_birth_date(TODAY, 2011, 13, None))
        self.assertIn("future", validate_birth_date(TODAY, 2027, 1, None))
        self.assertIn("not plausible", validate_birth_date(TODAY, 1900, 1, None))
        self.assertIn("not plausible", validate_birth_date(TODAY, 2025, 1, "a@b.hu"))


if __name__ == "__main__":
    unittest.main()
