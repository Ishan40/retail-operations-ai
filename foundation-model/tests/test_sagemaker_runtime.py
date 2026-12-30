import json
import unittest
from unittest.mock import patch, MagicMock

from src.analyze import app


class TestSageMakerRuntime(unittest.TestCase):

    @patch("src.analyze.app.get_sagemaker_runtime_client")
    def test_invokes_endpoint_with_expected_request(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_client.invoke_endpoint.return_value = {
            "Body": MagicMock(
                read=lambda: json.dumps({
                    "category": "delivery",
                    "score": 0.92,
                    "modelVersion": "retail-operations-v1",
                }).encode("utf-8")
            )
        }

        with patch.dict("os.environ", {
            "USE_MOCK_SAGEMAKER": "false",
            "SAGEMAKER_ENDPOINT_NAME": "retail-operations-endpoint",
            "SAGEMAKER_LOCAL_ENDPOINT_URL": "",
        }):
            result = app.classify_with_sagemaker(
                "The store replenishment delivery is delayed."
            )

        self.assertEqual(result["category"], "delivery")
        self.assertEqual(result["score"], 0.92)
        self.assertEqual(
            result["modelVersion"],
            "retail-operations-v1",
        )

        mock_client.invoke_endpoint.assert_called_once()

        call_args = mock_client.invoke_endpoint.call_args.kwargs

        self.assertEqual(
            call_args["EndpointName"],
            "retail-operations-endpoint",
        )
        self.assertEqual(call_args["ContentType"], "application/json")
        self.assertEqual(
            json.loads(call_args["Body"].decode("utf-8")),
            {
                "message": "The store replenishment delivery is delayed."
            },
        )

    @patch("src.analyze.app.get_sagemaker_runtime_client")
    def test_rejects_invalid_category(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_client.invoke_endpoint.return_value = {
            "Body": MagicMock(
                read=lambda: b'{"category":"unknown","score":0.9,"modelVersion":"v1"}'
            )
        }

        with patch.dict("os.environ", {
            "USE_MOCK_SAGEMAKER": "false",
            "SAGEMAKER_ENDPOINT_NAME": "retail-operations-endpoint",
            "SAGEMAKER_LOCAL_ENDPOINT_URL": "",
        }):
            with self.assertRaises(ValueError):
                app.classify_with_sagemaker("Test message")

    def test_requires_endpoint_name_in_live_mode(self):
        with patch.dict("os.environ", {
            "USE_MOCK_SAGEMAKER": "false",
            "SAGEMAKER_ENDPOINT_NAME": "",
            "SAGEMAKER_LOCAL_ENDPOINT_URL": "",
        }):
            with self.assertRaises(ValueError):
                app.classify_with_sagemaker("Test message")


if __name__ == "__main__":
    unittest.main()