
import unittest
from unittest.mock import patch

from src.analyze import app


class TestAnalyzePIIIntegration(unittest.TestCase):

    @patch("src.analyze.app.analyze_with_mock")
    def test_pii_is_masked_before_model_inference(self, mock_inference):
        mock_inference.return_value = {
            "sentiment": "negative",
            "urgency": "medium",
            "category": "service",
            "summary": "Customer reported an issue.",
            "recommendedAction": "Review the complaint.",
            "piiDetected": False,
        }

        original_message = (
            "Please contact me at test@example.com "
            "or call 202-555-0147."
        )

        with patch.dict("os.environ", {"USE_MOCK_BEDROCK": "true"}):
            result = app.analyze_message(original_message)

        # Verify the model received the sanitized message.
        model_input = mock_inference.call_args.args[0]

        self.assertNotIn("test@example.com", model_input)
        self.assertNotIn("202-555-0147", model_input)
        self.assertIn("[REDACTED]", model_input)

        # Verify the original PII detection result is preserved.
        self.assertTrue(result["piiDetected"])

        # Verify the original message was not passed to inference.
        self.assertNotEqual(model_input, original_message)


if __name__ == "__main__":
    unittest.main()
