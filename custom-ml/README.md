# Retail Store Operations Support and Issue-Triage System

An AI-powered prototype for classifying and routing retail store operational support requests. The system uses a custom machine learning classifier to identify the issue category, followed by an evaluation-gated model registration and deployment workflow on Amazon SageMaker AI.

The project also includes a complementary foundation-model workflow for analysing operational requests, extracting urgency and sentiment, generating summaries and recommended actions, and applying PII protection and output validation.

| Path | What you see |
|---|---|
| **Custom ML pipeline** | Train a TF-IDF and logistic regression classifier, evaluate it, apply a quality gate, register passing candidates and deploy approved models. |
| **Foundation-model workflow** | Analyse operational requests using a managed foundation model, protect sensitive information and validate outputs before downstream actions. |
| **Local practice** | Train the model, package it, serve it over HTTP and test routing decisions. |
| **AWS release** | Use SageMaker Pipelines, Model Registry, manual approval and a separate GitHub Actions deployment workflow. |

## Use case and classification

Retail stores submit operational support requests covering four categories:

- **Billing:** Supplier invoices, payment discrepancies and procurement charges.
- **Delivery:** Store replenishment, delayed shipments and stock delivery issues.
- **Service:** Supplier support and internal operational assistance.
- **Technical:** POS systems, inventory applications, refrigeration monitoring and other store technology.

Example request:

> We haven't received the dairy replenishment order scheduled for today. Several products are running out, and this is affecting our sales. Please investigate urgently.

The custom classifier predicts the operational category and confidence score. A routing policy then decides whether to route the request or send it for manual review.

## Run the local ML lab

### Environment

The local workflow has been tested on Windows with Python 3.12 and PowerShell.

The project uses a TF-IDF and logistic regression classifier trained on a synthetic retail operations dataset containing 160 labelled records across four categories:

- `billing`
- `delivery`
- `service`
- `technical`

The training script uses a deterministic stratified split: 120 records for training and 40 held out for evaluation.

### 1. Install dependencies

Create and install the Python environment:

```powershell
py -3.12 -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

### 2. Train and package the model

Run the following commands from the repository root:

```powershell
$env:WORKSHOP_MODEL_VERSION = "retail-operations-v1"

& ".\.venv\Scripts\python.exe" .\src\train.py

Remove-Item Env:WORKSHOP_MODEL_VERSION

tar -czf .\artifacts\model.tar.gz `
    -C .\artifacts `
    complaint_classifier.joblib model-version.txt
```

This creates the trained model and its version metadata under `artifacts/`, and packages both files into `artifacts/model.tar.gz`.

The Linux/macOS packaging helper is also available:

```bash
bash scripts/package-model.sh retail-operations-v1
```

### 3. Run the local inference server

Start the server from the repository root:

```powershell
& ".\.venv\Scripts\python.exe" .\src\serve.py serve `
    --bind 127.0.0.1 `
    --port 8080 `
    --model-dir artifacts
```

Keep the server running. Open a second terminal in the repository root.

Check the health endpoint:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8080/ping"
```

Expected response:

```json
{
  "status": "ok"
}
```

### 4. Submit a retail operations request

Send the sample event to the inference endpoint:

```powershell
$body = Get-Content .\events\complaint.json -Raw

$result = Invoke-RestMethod `
    -Uri "http://127.0.0.1:8080/invocations" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body

$result | Format-List
```

The response contains the predicted category, confidence score and model version.

### 5. Apply the routing policy

Save the inference result as JSON without a UTF-8 byte-order mark:

```powershell
$json = $result | ConvertTo-Json

[System.IO.File]::WriteAllText(
    (Join-Path (Get-Location) "artifacts\insight.json"),
    $json,
    [System.Text.UTF8Encoding]::new($false)
)
```

Test routing with a minimum confidence threshold of 0.35:

```powershell
& ".\.venv\Scripts\python.exe" .\src\action.py `
    .\artifacts\insight.json `
    --minimum-score 0.35
```

Test manual review with a threshold of 0.60:

```powershell
& ".\.venv\Scripts\python.exe" .\src\action.py `
    .\artifacts\insight.json `
    --minimum-score 0.60
```

Predictions meeting the configured confidence threshold are routed to their predicted category. Lower-confidence predictions are sent for manual review.

The SageMaker container uses Python 3.13; local and deployment environments are therefore validated separately.


### Evaluation results

The current local evaluation achieved:

| Metric | Result |
|---|---:|
| Training records | 120 |
| Holdout records | 40 |
| Accuracy | 87.5% |
| Billing recall | 100% |

These are preliminary results from a small synthetic dataset and should not be interpreted as evidence of production-level model performance.

**Note:** The local HTTP server is intended for development and testing. It does not implement authentication. The deployed SageMaker endpoint uses AWS IAM-based invocation controls.


## Run the AWS release

SageMaker builds and evaluates a candidate model. Candidates meeting the configured billing-recall threshold are registered with pending manual approval. A separate GitHub Actions workflow deploys the exact approved model package.

See [why model building and deployment are separated](docs/mlops.md#why-separate-model-building-and-deployment).

### Deploy the ML pipeline

Complete the [teaching account preflight](docs/deployment-demo-playbook.md#preflight), then run:

```bash
bash scripts/deploy.sh retail-operations-pipeline-v1
```

Inspect the SageMaker Pipeline execution, evaluation report and Model Registry package. Approve a passing package manually before deployment.

### Demonstrate rollback

Build a second candidate using a new release label, approve it and follow the blue/green rollback exercise in the deployment documentation.

See [approval and deployment](docs/model-registry-ci-cd.md) and [rollback instructions](docs/deployment-demo-playbook.md#demonstrate-bluegreen-rollback).

## Project contributions

This project builds on the lecturer-provided SageMaker and foundation-model workshop repositories.

The original pipeline structure, deployment infrastructure and core architectural patterns are retained where appropriate. Project-specific contributions include the synthetic retail operations dataset, adaptation of the classification workflow, PII protection, input/output validation, failure handling, and retail-oriented analysis and routing behaviour.

The implementation and evaluation documentation distinguish inherited workshop components from additional work completed for this project.

## Documentation

- [Architecture](docs/architecture/README.md)
- [Instructor guide](docs/instructor-guide.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Cost and cleanup](docs/costing.md)

## License

This workshop is available under the [MIT License](LICENSE).