
import json
import unittest
from unittest.mock import patch

from src.analyze import app


class TestAnalyzeOutputSafetyIntegration(unittest.TestCase):

    def test_unsafe_model_output_does_not_reach_downstream(self):
        complaint_id = "complaint-test-001"

        unsafe_model_output = {
            "sentiment": "negative",
            "urgency": "medium",
            "category": "delivery",
            "piiDetected": False,
            "summary": "Customer contact email is test@example.com.",
            "recommendedAction": "Review the delivery complaint.",
        }

        existing_item = {
            "complaintId": complaint_id,
            "processingStatus": "RECEIVED",
            "submittedAt": "2026-12-30T10:00:00Z",
            "rawS3Key": "complaints/test.json",
        }

        with (
            patch.dict("os.environ", {"USE_MOCK_BEDROCK": "true"}),
            patch(
                "src.analyze.app.load_complaint_from_s3",
                return_value={"message": "My delivery is late."},
            ),
            patch(
                "src.analyze.app.validate_complaint_payload"
            ),
            patch(
                "src.analyze.app.get_existing_insight_item",
                return_value=existing_item,
            ),
            patch(
                "src.analyze.app.build_mock_model_output",
                return_value=json.dumps(unsafe_model_output),
            ),
            patch(
                "src.analyze.app.update_processing_status"
            ) as mock_update_status,
            patch(
                "src.analyze.app.update_insight_item"
            ) as mock_update_insight,
            patch(
                "src.analyze.app.emit_complaint_analyzed_event"
            ) as mock_emit_event,
        ):
            event = {
                "detail": {
                    "complaintId": complaint_id,
                    "s3Bucket": "test-bucket",
                    "s3Key": "complaints/test.json",
                    "submittedAt": "2026-12-30T10:00:00Z",
                }
            }

            with self.assertRaisesRegex(ValueError, "summary"):
                app.lambda_handler(event, None)

        mock_update_status.assert_called_once_with(
            complaint_id,
            "FAILED_ANALYSIS",
        )
        mock_update_insight.assert_not_called()
        mock_emit_event.assert_not_called()


if __name__ == "__main__":
    unittest.main()
