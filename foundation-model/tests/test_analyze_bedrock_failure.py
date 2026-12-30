
import unittest
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError

from src.analyze import app


class TestAnalyzeBedrockFailure(unittest.TestCase):

    def test_bedrock_failure_marks_complaint_failed(self):
        complaint_id = "complaint-bedrock-failure-001"

        existing_item = {
            "complaintId": complaint_id,
            "processingStatus": "RECEIVED",
            "submittedAt": "2026-12-30T10:00:00Z",
            "rawS3Key": "complaints/test.json",
        }

        bedrock_client = Mock()
        bedrock_client.converse.side_effect = ClientError(
            {
                "Error": {
                    "Code": "ServiceUnavailableException",
                    "Message": "Simulated Bedrock service outage",
                }
            },
            "Converse",
        )

        event = {
            "detail": {
                "complaintId": complaint_id,
                "s3Bucket": "test-bucket",
                "s3Key": "complaints/test.json",
                "submittedAt": "2026-12-30T10:00:00Z",
            }
        }

        with (
            patch.dict(
                "os.environ",
                {"USE_MOCK_BEDROCK": "false"},
            ),
            patch(
                "src.analyze.app.load_complaint_from_s3",
                return_value={"message": "My delivery is late."},
            ),
            patch("src.analyze.app.validate_complaint_payload"),
            patch(
                "src.analyze.app.get_existing_insight_item",
                return_value=existing_item,
            ),
            patch(
                "src.analyze.app.get_bedrock_runtime_client",
                return_value=bedrock_client,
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
            with self.assertRaises(ClientError):
                app.lambda_handler(event, None)

        bedrock_client.converse.assert_called_once()

        mock_update_status.assert_called_once_with(
            complaint_id,
            "FAILED_ANALYSIS",
        )
        mock_update_insight.assert_not_called()
        mock_emit_event.assert_not_called()


if __name__ == "__main__":
    unittest.main()
