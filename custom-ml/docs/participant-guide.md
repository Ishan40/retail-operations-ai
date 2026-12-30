# Participant lab

Follow the instructor during the live demo. To run the AWS lab later, use the repo root, AWS CLI v2 with credentials that can invoke the endpoint, and your instructor's Region and endpoint name. Python is needed for the routing exercise. To practice without an AWS endpoint, use the [local lab](../README.md#run-the-local-lab) with the same fixtures.

## 1. Trace the training artifact

Follow the [Studio walkthrough](deployment-demo-playbook.md#inspect-the-run-in-studio) using the instructor’s execution ARN. Find the training artifact, evaluation report, and approved model package. Match the package’s release version to the endpoint response. If your role only allows invocation, follow along as the instructor runs the inspection commands.

## 2. Classify a retail operations ticket

```bash
mkdir -p artifacts
endpoint='sagemaker-ai-signal-insight-action-workshop' # Replace if your instructor shares a different name.
aws sagemaker-runtime invoke-endpoint \
  --endpoint-name "$endpoint" \
  --content-type application/json \
  --body fileb://events/complaint.json artifacts/aws-retail-insight.json &&
  cat artifacts/aws-retail-insight.json
```

Use the instructor's AWS Region for both invoke commands. Find the category, score, and deployed version. Check that `modelVersion` matches the release your instructor deployed. Keep the retail operations result for the threshold exercise.

## 3. Decide how to act

```bash
python src/action.py artifacts/aws-retail-insight.json --minimum-score 0.35
python src/action.py artifacts/aws-retail-insight.json --minimum-score 0.60
```

Run the routing exercise using two thresholds: one below and one above the prediction's confidence score. Observe how the decision changes between automatic category routing and manual review. Then invoke events/complaint-ambiguous.json and save that result separately. Which categories could a human reasonably choose for it? Discuss how a higher threshold might increase manual reviews and what labelled examples would be needed to select an appropriate threshold.

## 4. Inspect a rejected signal

Send the malformed fixture in a separate invocation:

```bash
aws sagemaker-runtime invoke-endpoint \
  --endpoint-name "$endpoint" \
  --content-type application/json \
  --body fileb://events/complaint-invalid.json artifacts/aws-rejected.json
```

Expect the command to fail with `ModelError`. The container returned HTTP 400. The AWS service wraps that as HTTP 424 and includes the original status in the error details. For the local lab, send the same fixture with `curl -i` to see the container status directly. [AWS InvokeEndpoint errors](https://docs.aws.amazon.com/sagemaker/latest/APIReference/API_runtime_InvokeEndpoint.html#API_runtime_InvokeEndpoint_Errors)

## Observe content screening

In the instructor's content screening lab, compare an ordinary retail operations ticket with a supplier payment ticket containing a synthetic email address. Observe the inference JSON for the request that passes screening and the intervention message when screening stops the other request before it reaches the endpoint.

## Observe the rollout

During the instructor's [rollback drill](model-registry-ci-cd.md#demonstrate-rollback), use a fresh response after the alarm to check that the endpoint serves the baseline `modelVersion` again.
