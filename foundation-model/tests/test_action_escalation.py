
import unittest
from src.action import app


class TestActionEscalation(unittest.TestCase):

    def test_high_urgency_delivery_is_escalated(self):
        analysis = {
            "complaintId": "retail-001",
            "urgency": "high",
            "sentiment": "negative",
            "category": "delivery",
            "piiDetected": False,
        }

        result = app.evaluate_escalation_rules(analysis)

        self.assertTrue(result["shouldEscalate"])
        self.assertIn("urgency_high", result["reasons"])

    def test_low_urgency_service_is_not_escalated(self):
        analysis = {
            "complaintId": "retail-002",
            "urgency": "low",
            "sentiment": "neutral",
            "category": "service",
            "piiDetected": False,
        }

        result = app.evaluate_escalation_rules(analysis)

        self.assertFalse(result["shouldEscalate"])
        self.assertEqual(result["reasons"], [])


    def test_manual_review_triggers_escalation(self):
        analysis = {
            "complaintId": "retail-003",
            "urgency": "low",
            "sentiment": "neutral",
            "category": "other",
            "piiDetected": False,
            "manualReview": True,
        }

        result = app.evaluate_escalation_rules(analysis)

        self.assertTrue(result["shouldEscalate"])
        self.assertIn("manual_review", result["reasons"])

    def test_missing_manual_review_defaults_to_false(self):
        event = {
            "detail": {
                "complaintId": "retail-004",
                "urgency": "low",
                "sentiment": "neutral",
                "category": "service",
                "piiDetected": False,
            }
        }

        result = app.normalize_detail(event)

        self.assertFalse(result["manualReview"])


if __name__ == "__main__":
    unittest.main()
