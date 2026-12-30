import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIPELINE_SCRIPT = ROOT / "scripts" / "pipeline-definition.py"


def load_pipeline():
    args = [
        "test-bucket",
        "s3://test-bucket/data",
        "training-image",
        "serving-image",
        "arn:aws:iam::123456789012:role/test-role",
        "test-package-group",
        "test-version",
        "ml.m5.large",
        "ml.m5.large",
        "ml.m5.large",
    ]

    result = subprocess.run(
        [sys.executable, str(PIPELINE_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


class TestModelRegistrationGate(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pipeline = load_pipeline()
        cls.gate = cls.pipeline["Steps"][-1]["Arguments"]

    def select_gate_branch(self, billing_recall):
        """Evaluate the generated pipeline condition locally."""
        condition = self.gate["Conditions"][0]

        self.assertEqual(
            condition["Type"],
            "GreaterThanOrEqualTo",
        )

        threshold_parameter = condition["RightValue"]["Get"].split(".")[-1]

        threshold = next(
            parameter["DefaultValue"]
            for parameter in self.pipeline["Parameters"]
            if parameter["Name"] == threshold_parameter
        )

        if billing_recall >= threshold:
            return self.gate["IfSteps"]

        return self.gate["ElseSteps"]

    def test_default_threshold_is_050(self):
        threshold = self.pipeline["Parameters"][0]["DefaultValue"]
        self.assertEqual(threshold, 0.50)

    def test_passing_model_selects_registration_branch(self):
        selected_steps = self.select_gate_branch(0.50)

        self.assertEqual(
            [step["Name"] for step in selected_steps],
            ["RegisterCandidate"],
        )
        self.assertEqual(selected_steps[0]["Type"], "RegisterModel")
        self.assertEqual(
            selected_steps[0]["Arguments"]["ModelApprovalStatus"],
            "PendingManualApproval",
        )

    def test_failing_model_cannot_select_registration_branch(self):
        selected_steps = self.select_gate_branch(0.25)

        self.assertEqual(
            [step["Name"] for step in selected_steps],
            ["RejectBelowThreshold"],
        )
        self.assertEqual(selected_steps[0]["Type"], "Fail")

        registration_steps = [
            step for step in selected_steps
            if step["Type"] == "RegisterModel"
        ]

        self.assertEqual(registration_steps, [])

    def test_model_above_threshold_selects_registration_branch(self):
        selected_steps = self.select_gate_branch(0.75)

        self.assertTrue(
            any(step["Type"] == "RegisterModel" for step in selected_steps)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
