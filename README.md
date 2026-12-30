# A Secure AI-Powered Retail Store Operations Support and Issue-Triage System

## 1. Project Overview

This project implements a prototype AI-powered system for analysing, classifying and routing retail store operational support requests.

It combines two complementary AI approaches:

- **Custom machine learning:** A TF-IDF and Logistic Regression classifier predicts the operational issue category and confidence score.
- **Managed foundation model:** A foundation-model workflow analyses requests to identify urgency and sentiment, generate summaries and recommend actions.

The system incorporates evaluation-based model registration logic, PII protection, output validation, failure handling and confidence-based manual review.

The prototype builds on two lecturer-provided AWS workshop repositories, adapted and integrated for a retail operations use case.

### Assignment Proposal

The proposed system supports retail store operations teams by classifying, analysing and prioritising store support requests. A custom machine-learning classifier predicts the operational issue category, while Amazon Bedrock is intended to provide summaries, urgency assessment and recommended actions. The prototype uses synthetic retail request data and is designed for AWS, combining SageMaker with event-driven serverless services. Low-confidence classifications or foundation-model dependency failures could otherwise cause incorrect prioritisation or missed escalation; confidence-based manual review, output validation and safe failure handling are therefore included. Local foundation-model tests currently use a mock Bedrock adapter; live Bedrock invocation has not been verified.

## 2. Business Use Case

Retail stores submit operational requests covering:

| Category | Examples |
|---|---|
| Billing | Supplier invoices and payment discrepancies |
| Delivery | Replenishment delays and missing stock deliveries |
| Service | Supplier support and operational assistance |
| Technical | POS, inventory systems and refrigeration technology |
| Compliance | Compliance-related issues identified by the foundation model |
| Other | Unclassified or low-confidence requests |

Example: A store reports that its scheduled dairy replenishment delivery has not arrived and several products are running out.

The custom classifier identifies the likely category. The foundation model extracts urgency, sentiment, a summary and a recommended action. A reconciliation policy determines the final category and whether manual review is required.

## 3. Architecture

The system has two connected processing components.

### 3.1 Custom ML and Model Lifecycle

1. Synthetic retail operations data is used to train a TF-IDF and Logistic Regression classifier.
2. The model is evaluated on a held-out test dataset.
3. An evaluation-based quality gate checks the configured billing-recall threshold.
4. Passing candidates enter the SageMaker Model Registry with pending manual approval.
5. A separate GitHub Actions workflow is configured to deploy an approved model package.
6. The serving application exposes versioned inference.

### 3.2 Foundation-Model Analysis and Action Workflow

1. An operational request is submitted through the ingestion API.
2. The raw request is stored and an event is published.
3. The analysis function masks detected PII before model inference.
4. The custom classifier provides the issue category and confidence score.
5. The foundation model produces structured operational analysis.
6. Output validation rejects unsafe or invalid results.
7. A reconciliation policy determines the final category and manual-review status.
8. Successful analysis is persisted and an event triggers the action function.
9. The action function applies escalation rules. Downstream actions are simulated.
10. A query API returns the complaint status and analysis.

### 3.3 Architecture Diagram

```mermaid
flowchart TD
    A[Retail Store Request] --> B[Ingestion API]
    B --> C[S3 Raw Request]
    B --> D[EventBridge: ComplaintReceived]
    D --> E[Analysis Lambda]
    E --> F[PII Detection and Masking]
    F --> G[Custom ML Classifier]
    F --> I[Foundation Model]
    G --> H[Confidence and Category Reconciliation]
    I --> J[Output Validation and Safety Checks]
    J --> H
    H --> K[DynamoDB: Analysis Result]
    K --> L[EventBridge: ComplaintAnalyzed]
    L --> M[Action Lambda]
    M --> N[Escalation Decision]
    N --> O[Simulated Downstream Action]
    K --> P[Query API]
```

The custom ML classifier is independently developed and served as a versioned inference component. Its local HTTP endpoint was used to demonstrate integration with the foundation-model analysis application.

## 4. Repository Structure

```text
retail-operations-ai/
├── custom-ml/
│   ├── data/
│   ├── src/
│   ├── tests/
│   ├── scripts/
│   ├── docs/
│   ├── Dockerfile
│   ├── template.yaml
│   └── requirements.txt
├── foundation-model/
│   ├── src/
│   │   ├── ingest/
│   │   ├── analyze/
│   │   ├── action/
│   │   └── query/
│   ├── tests/
│   ├── events/
│   └── template.yaml
└── .github/
    └── workflows/
        ├── ci.yml
        └── deploy-approved.yml
```

## 5. Local Setup and Execution

The project was developed and validated using AWS CloudShell, Python and Docker.

### 5.1 Custom ML

```bash
cd custom-ml
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
bash scripts/smoke-containers.sh
```

The smoke test builds and exercises the training and serving containers, including inference and invalid-request handling.

### 5.2 Foundation Model

```bash
cd foundation-model
PYTHONPATH=. python3 -m unittest discover -s tests -v
sam validate --lint --region us-east-1
sam build --template-file template.yaml
```

The foundation-model workflow defaults to mock Bedrock analysis for repeatable local testing.

### 5.3 Integrated Classifier Test

Start the custom ML serving container using the instructions in the custom ML README. Then run:

```bash
cd foundation-model

PYTHONPATH=. \
SAGEMAKER_LOCAL_ENDPOINT_URL=http://127.0.0.1:8080 \
python3 -m unittest discover -s tests \
  -p 'test_analyze_sagemaker_integration.py' -v
```

This test calls the actual locally served custom classifier. The foundation-model response is mocked during this test.

## 6. Evaluation and Testing Evidence

The custom classifier was trained using 160 synthetic retail operations records:

- Training records: 120
- Held-out evaluation records: 40
- Accuracy: 87.5%
- Billing recall: 100%

These are preliminary results from a small synthetic dataset and should not be interpreted as evidence of production-level model performance.

### Local Validation Results

| Validation | Result |
|---|---|
| Custom ML quality-gate tests | 4 passed |
| Custom ML container smoke test | Passed |
| Foundation-model test suite | 36 passed, 1 skipped |
| Local custom ML–foundation-model integration | 4 passed |
| CloudFormation lint | Passed |
| SAM template validation | Passed |
| SAM build | Passed |

The skipped foundation-model test is the optional local classifier integration test. It was executed separately with the local endpoint configured and passed.

## 7. Security and Safety Controls

The prototype includes:

- PII masking before model inference.
- Structured output validation.
- Rejection of outputs containing detected sensitive identifiers.
- Confidence-based manual review.
- Safe handling of simulated foundation-model dependency failures.
- Event validation before downstream action processing.
- IAM-based invocation configuration for the intended deployed SageMaker endpoint.
- The foundation-model API template does not currently configure API Gateway authentication; authenticated API access remains a deployment improvement.

PII detection is based on pattern matching and cannot guarantee detection of every possible identifier. The local HTTP classifier endpoint is for development and testing and does not implement authentication.

## 8. Model Approval, Deployment and Rollback

The custom ML component includes:

- A SageMaker Pipeline definition.
- An evaluation-based model registration gate.
- Pending manual approval for passing candidates.
- A separate GitHub Actions deployment workflow.
- A blue/green deployment and rollback demonstration strategy.

The local tests validate the generated pipeline gate logic. They do not execute the SageMaker Model Registry API or prove a live AWS registration.

**Deployment status:** AWS deployment and live rollback have not been executed. Attempts to validate CloudFormation deployment in the available AWS account were blocked by an AWS Organizations Service Control Policy. The deployment workflow is defined in the repository but has not been executed through GitHub Actions or verified in AWS.

## 9. Cost and Resource Management

Local tests, Docker builds, SAM validation and SAM builds do not deploy AWS resources.

Live deployment may incur charges for SageMaker, S3, Lambda, API Gateway, DynamoDB, EventBridge and Amazon Bedrock. Deployment should only proceed in an authorised AWS environment after reviewing permissions and estimated costs.

See the component costing and cleanup documentation before deploying.

## 10. Contributions and Source Attribution

This project builds on the lecturer-provided workshop repositories:

- https://github.com/rav94/sagemaker-ai-signal-to-action-workshop
- https://github.com/rav94/ai-signal-insight-action-workshop

The original workshop structures and architectural patterns were reused and adapted.

Project-specific work includes the synthetic retail operations dataset, retail classification adaptation, model evaluation and registration-gate tests, local classifier integration, PII protection and output-safety validation, confidence reconciliation, retail-oriented action rules, and consolidated documentation and workflows.

The original component licences are retained in their respective directories.

## 11. Further Documentation

- Custom ML: `custom-ml/README.md`
- Foundation-model workflow: `foundation-model/README.md`
- Custom ML architecture and deployment: `custom-ml/docs/`
- Foundation-model architecture and deployment: `foundation-model/docs/`
- CI workflow: `.github/workflows/ci.yml`
- Approved deployment workflow: `.github/workflows/deploy-approved.yml`
- Technical decision note: `docs/technical-decision-note.md`
- Assessment evidence mapping: `docs/assessment-evidence.md`
- Test and build evidence: `evidence/`
