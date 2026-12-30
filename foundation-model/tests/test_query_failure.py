
import unittest
from unittest.mock import patch

from botocore.exceptions import ClientError

from src.query import app


class TestQueryFailure(unittest.TestCase):

    def test_aws_failure_returns_safe_500_response(self):
        event = {
            "pathParameters": {
                "complaintId": "complaint-test-001"
            }
        }

        simulated_error = ClientError(
            {
                "Error": {
                    "Code": "InternalServerError",
                    "Message": "Sensitive internal AWS error details",
                }
            },
            "GetItem",
        )

        with patch(
            "src.query.app.get_complaint_item",
            side_effect=simulated_error,
        ):
            result = app.lambda_handler(event, None)

        self.assertEqual(result["statusCode"], 500)

        self.assertEqual(
            result["body"],
            '{"error": "Unable to retrieve complaint at this time"}',
        )

        self.assertNotIn("Sensitive internal AWS error details", result["body"])
        self.assertNotIn("InternalServerError", result["body"])


if __name__ == "__main__":
    unittest.main()
