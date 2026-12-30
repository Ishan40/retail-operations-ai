
import unittest
from unittest.mock import patch

from src.action import app


class TestActionValidation(unittest.TestCase):

    def setUp(self):
        self.valid_event = {
            "detail": {
                "complaintId": "complaint-001",
                "urgency": "medium",
                "sentiment": "negative",
                "category": "billing",
                "piiDetected": False,
            }
        }

    def test_valid_event_is_accepted(self):
        result = app.normalize_detail(self.valid_event)

        self.assertEqual(result["complaintId"], "complaint-001")
        self.assertEqual(result["urgency"], "medium")
        self.assertEqual(result["sentiment"], "negative")
        self.assertEqual(result["category"], "billing")
        self.assertIs(result["piiDetected"], False)

    def test_string_false_is_rejected(self):
        event = {
            "detail": {
                **self.valid_event["detail"],
                "piiDetected": "false",
            }
        }

        with self.assertRaises(ValueError):
            app.normalize_detail(event)

    def test_invalid_enum_values_are_rejected(self):
        for field, value in (
            ("urgency", "critical"),
            ("sentiment", "unknown"),
            ("category", "unknown"),
        ):
            with self.subTest(field=field):
                event = {
                    "detail": {
                        **self.valid_event["detail"],
                        field: value,
                    }
                }

                with self.assertRaises(ValueError):
                    app.normalize_detail(event)

    def test_missing_complaint_id_is_rejected(self):
        event = {
            "detail": {
                **self.valid_event["detail"],
                "complaintId": "",
            }
        }

        with self.assertRaises(ValueError):
            app.normalize_detail(event)

    def test_missing_detail_is_rejected(self):
        with self.assertRaises(ValueError):
            app.normalize_detail({})

    @patch("src.action.app.persist_action_result")
    @patch("src.action.app.evaluate_escalation_rules")
    def test_invalid_event_does_not_reach_action_processing(
        self, mock_evaluate, mock_persist
    ):
        event = {
            "detail": {
                **self.valid_event["detail"],
                "piiDetected": "false",
            }
        }

        with self.assertRaises(ValueError):
            app.lambda_handler(event, None)

        mock_evaluate.assert_not_called()
        mock_persist.assert_not_called()


if __name__ == "__main__":
    unittest.main()
