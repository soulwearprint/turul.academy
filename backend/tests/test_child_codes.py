import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core import child_codes as C  # noqa: E402
from core.ratelimit import FailureLimiter  # noqa: E402


class CodeTests(unittest.TestCase):
    def test_new_codes_use_the_alphabet_and_differ(self):
        codes = {C.new_code() for _ in range(200)}
        self.assertEqual(len(codes), 200)
        for c in codes:
            self.assertEqual(len(c), C.CODE_LENGTH)
            self.assertTrue(set(c) <= set(C.ALPHABET))

    def test_alphabet_has_no_lookalikes(self):
        self.assertFalse(set("01OIL") & set(C.ALPHABET))

    def test_normalize_accepts_what_a_child_types(self):
        c = C.new_code()
        shown = C.display_code(c)
        self.assertEqual(C.normalize(shown), c)
        self.assertEqual(C.normalize(shown.lower()), c)
        self.assertEqual(C.normalize(f"  {shown[:5]} {shown[6:]} "), c)

    def test_normalize_rejects_everything_else(self):
        for bad in ["", "ABC", "A" * 11, "0O1IL" * 2, "ABCDE-FGHJ!", None]:
            self.assertEqual(C.normalize(bad), "", bad)

    def test_hash_and_password_are_keyed_and_different(self):
        code = C.new_code()
        a, b = C.code_hash("pepper-a", code), C.code_hash("pepper-b", code)
        self.assertNotEqual(a, b)
        self.assertEqual(a, C.code_hash("pepper-a", code))
        self.assertRegex(a, r"^[0-9a-f]{64}$")
        self.assertNotEqual(C.code_hash("pepper-a", code), C.auth_password("pepper-a", code))
        self.assertLessEqual(len(C.auth_password("pepper-a", code)), 72)   # bcrypt limit Auth applies

    def test_synthetic_email_is_unique_and_on_the_given_domain(self):
        a, b = C.synthetic_email("child.invalid"), C.synthetic_email("child.invalid")
        self.assertNotEqual(a, b)
        self.assertTrue(a.endswith("@child.invalid"))


class LimiterTests(unittest.TestCase):
    def test_blocks_after_max_failures_and_frees_after_the_window(self):
        now = [0.0]
        lim = FailureLimiter(3, 100, clock=lambda: now[0])
        for _ in range(3):
            self.assertFalse(lim.blocked("ip"))
            lim.record_failure("ip")
        self.assertTrue(lim.blocked("ip"))
        self.assertFalse(lim.blocked("other"))
        now[0] = 101
        self.assertFalse(lim.blocked("ip"))

    def test_success_clears_the_count(self):
        lim = FailureLimiter(2, 100)
        lim.record_failure("ip"); lim.record_failure("ip")
        self.assertTrue(lim.blocked("ip"))
        lim.reset("ip")
        self.assertFalse(lim.blocked("ip"))


if __name__ == "__main__":
    unittest.main()
