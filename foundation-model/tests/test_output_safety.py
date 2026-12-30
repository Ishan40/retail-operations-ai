
import unittest

from src.analyze.app import validate_analysis_schema


class TestOutputSafety(unittest.TestCase):

    def valid_output(self):
        return {
            "sentiment": "negative",
            "urgency": "medium",
            "category": "billing",
            "piiDetected": False,
            "summary": "Customer reports an incorrect charge.",
            "recommendedAction": "Review the transaction.",
        }

    def test_safe_output_is_accepted(self):
        result = validate_analysis_schema(self.valid_output())
        self.assertEqual(result["category"], "billing")

    def test_email_in_summary_is_rejected(self):
        data = self.valid_output()
        data["summary"] = "Contact customer at test@example.com."
        with self.assertRaisesRegex(ValueError, "summary"):
            validate_analysis_schema(data)

    def test_phone_in_recommended_action_is_rejected(self):
        data = self.valid_output()
        data["recommendedAction"] = "Call customer at +94 77 123 4567."
        with self.assertRaisesRegex(ValueError, "recommendedAction"):
            validate_analysis_schema(data)

    def test_payment_card_in_summary_is_rejected(self):
        data = self.valid_output()
        data["summary"] = "Card number 4111 1111 1111 1111 was exposed."
        with self.assertRaisesRegex(ValueError, "summary"):
            validate_analysis_schema(data)

    def test_passport_in_summary_is_rejected(self):
        data = self.valid_output()
        data["summary"] = "Passport number is N1234567."
        with self.assertRaisesRegex(ValueError, "summary"):
            validate_analysis_schema(data)

    def test_national_id_in_summary_is_rejected(self):
        data = self.valid_output()
        data["summary"] = "Customer NIC is 199012345678."
        with self.assertRaisesRegex(ValueError, "summary"):
            validate_analysis_schema(data)

    def test_sensitive_context_without_identifier_is_accepted(self):
        data = self.valid_output()
        data["summary"] = "Customer needs help updating passport details."
        result = validate_analysis_schema(data)
        self.assertIn("passport", result["summary"])


if __name__ == "__main__":
    unittest.main()
