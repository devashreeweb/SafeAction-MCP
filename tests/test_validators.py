import unittest
from approval.validators import validate_issue


class ValidatorTests(unittest.TestCase):
    def test_valid_issue(self):
        self.assertEqual(
            validate_issue("  Login bug  ", "  Cannot sign in  "),
            ("Login bug", "Cannot sign in"),
        )

    def test_title_too_short(self):
        with self.assertRaises(ValueError):
            validate_issue("bug", "")


if __name__ == "__main__":
    unittest.main()
