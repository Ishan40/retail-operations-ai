
import unittest

from src.analyze.pii_protection import sanitize_message


class TestPIIProtection(unittest.TestCase):

    def test_normal_message(self):
        result = sanitize_message(
            "My account was charged twice this month."
        )

        self.assertFalse(result["pii_detected"])
        self.assertEqual(
            result["sanitized_message"],
            "My account was charged twice this month."
        )

    def test_email_masking(self):
        email = "test.user@example.com"

        result = sanitize_message(
            f"Please contact me at {email}."
        )

        self.assertTrue(result["pii_detected"])
        self.assertNotIn(
            email,
            result["sanitized_message"]
        )
        self.assertIn(
            "[REDACTED]",
            result["sanitized_message"]
        )
        self.assertIn("email", result["detected_types"])

    def test_phone_masking(self):
        phone = "202-555-0147"

        result = sanitize_message(
            f"Please call me at {phone}."
        )

        self.assertTrue(result["pii_detected"])
        self.assertNotIn(
            phone,
            result["sanitized_message"]
        )
        self.assertIn("phone", result["detected_types"])

    def test_credit_card_masking(self):
        # Synthetic test number that passes the Luhn check.
        card = "4111111111111111"

        result = sanitize_message(
            f"My credit card number is {card}."
        )

        self.assertTrue(result["pii_detected"])
        self.assertNotIn(
            card,
            result["sanitized_message"]
        )
        self.assertIn(
            "payment_card",
            result["detected_types"]
        )

    def test_sri_lankan_nic_masking(self):
        nic = "199012345678"

        result = sanitize_message(
            f"My national ID is {nic}."
        )

        self.assertTrue(result["pii_detected"])
        self.assertNotIn(
            nic,
            result["sanitized_message"]
        )
        self.assertIn(
            "national_id",
            result["detected_types"]
        )

    def test_passport_number_masking(self):
        passport = "N1234567"

        result = sanitize_message(
            f"My passport number is {passport}."
        )

        self.assertTrue(result["pii_detected"])
        self.assertNotIn(
            passport,
            result["sanitized_message"]
        )
        self.assertIn(
            "passport",
            result["detected_types"]
        )

    def test_sensitive_context_without_actual_identifier(self):
        message = (
            "My passport number and national ID details "
            "were exposed in your support thread."
        )

        result = sanitize_message(message)

        self.assertTrue(result["pii_detected"])
        self.assertEqual(
            result["sanitized_message"],
            message
        )
        self.assertIn(
            "sensitive_context",
            result["detected_types"]
        )

    def test_invalid_empty_message(self):
        with self.assertRaises(ValueError):
            sanitize_message("")

    def test_invalid_non_string_message(self):
        with self.assertRaises(ValueError):
            sanitize_message(None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
