import json
import unittest
from unittest.mock import patch, MagicMock

from src.analyze import app


class TestSageMakerIntegration(unittest.TestCase):

    def setUp(self):
        self.classifier_result = {
            "category": "delivery",
            "score": 0.90,
            "modelVersion": "retail-operations-v1",
        }

        self.bedrock_result = {
            "sentiment": "negative",
            "urgency": "high",
            "category": "service",
            "piiDetected": False,
            "summary": "Store replenishment delivery is delayed.",
            "recommendedAction": "Contact the supplier.",
            "guardrailStatus": "CLEAR",
            "guardrailTracePresent": False,
        }

    @patch("src.analyze.app.analyze_with_mock")
    @patch("src.analyze.app.classify_with_sagemaker")
    def test_sagemaker_category_overrides_ordinary_bedrock_category(
        self, mock_classifier, mock_bedrock
    ):
        mock_classifier.return_value = self.classifier_result
        mock_bedrock.return_value = self.bedrock_result

        with patch.dict("os.environ", {
            "USE_MOCK_BEDROCK": "true",
            "SAGEMAKER_MIN_CONFIDENCE": "0.50",
        }):
            result = app.analyze_message(
                "The store replenishment delivery has not arrived."
            )

        self.assertEqual(result["category"], "delivery")
        self.assertEqual(result["classifierCategory"], "delivery")
        self.assertEqual(result["classifierScore"], 0.90)
        self.assertEqual(
            result["classifierModelVersion"],
            "retail-operations-v1",
        )
        self.assertFalse(result["manualReview"])

    @patch("src.analyze.app.analyze_with_mock")
    @patch("src.analyze.app.classify_with_sagemaker")
    def test_low_confidence_requires_manual_review(
        self, mock_classifier, mock_bedrock
    ):
        mock_classifier.return_value = {
            **self.classifier_result,
            "score": 0.30,
        }
        mock_bedrock.return_value = self.bedrock_result

        with patch.dict("os.environ", {
            "USE_MOCK_BEDROCK": "true",
            "SAGEMAKER_MIN_CONFIDENCE": "0.50",
        }):
            result = app.analyze_message("An unclear store operations request.")

        self.assertEqual(result["category"], "other")
        self.assertTrue(result["manualReview"])

    @patch("src.analyze.app.analyze_with_mock")
    @patch("src.analyze.app.classify_with_sagemaker")
    def test_compliance_category_overrides_sagemaker(
        self, mock_classifier, mock_bedrock
    ):
        mock_classifier.return_value = self.classifier_result
        mock_bedrock.return_value = {
            **self.bedrock_result,
            "category": "compliance",
        }

        with patch.dict("os.environ", {
            "USE_MOCK_BEDROCK": "true",
            "SAGEMAKER_MIN_CONFIDENCE": "0.50",
        }):
            result = app.analyze_message(
                "A store operations request involving compliance."
            )

        self.assertEqual(result["category"], "compliance")
        self.assertFalse(result["manualReview"])


@unittest.skipUnless(
    __import__("os").getenv("SAGEMAKER_LOCAL_ENDPOINT_URL"),
    "Local classifier endpoint is not configured",
)
class TestLocalClassifierIntegration(unittest.TestCase):

    @patch("src.analyze.app.analyze_with_mock")
    def test_real_classifier_drives_manual_review(self, mock_bedrock):
        mock_bedrock.return_value = {
            "sentiment": "negative",
            "urgency": "high",
            "category": "service",
            "piiDetected": False,
            "summary": "Store replenishment delivery is delayed.",
            "recommendedAction": "Contact the supplier.",
            "guardrailStatus": "CLEAR",
            "guardrailTracePresent": False,
        }

        message = (
            "We have not received the dairy replenishment order scheduled "
            "for today. Several products are running out, and this is "
            "affecting our sales."
        )

        with patch.dict("os.environ", {
            "USE_MOCK_SAGEMAKER": "false",
            "USE_MOCK_BEDROCK": "true",
            "SAGEMAKER_MIN_CONFIDENCE": "0.50",
        }):
            result = app.analyze_message(message)

        self.assertEqual(result["classifierCategory"], "delivery")
        self.assertEqual(
            result["classifierModelVersion"],
            "retail-operations-v1",
        )
        self.assertGreaterEqual(result["classifierScore"], 0.0)
        self.assertLessEqual(result["classifierScore"], 1.0)
        self.assertEqual(result["category"], "other")
        self.assertTrue(result["manualReview"])


if __name__ == "__main__":
    unittest.main()