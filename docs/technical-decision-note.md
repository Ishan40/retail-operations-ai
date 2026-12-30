# Technical Decision Note
## A Secure AI-Powered Retail Store Operations Support and Issue-Triage System

### 1. Architecture and design

The prototype combines a custom text classifier with a foundation-model analysis workflow. The classifier predicts billing, delivery, service or technical categories using TF-IDF features and logistic regression. Amazon Bedrock is intended to generate summaries, assess urgency and recommend actions.

The foundation-model workflow uses AWS Lambda, S3, EventBridge and DynamoDB. Synthetic retail support data is used for model development, and mock Bedrock mode supports local testing.

### 2. Model evaluation and release control

The SageMaker pipeline definition separates training, evaluation and conditional model registration. A quality gate checks billing recall against a configurable minimum of 0.50. Passing candidates are registered with `PendingManualApproval`, separating automated evaluation from release approval.

Evaluation on 40 held-out records, from a dataset of 160 synthetic records, achieved 87.5% accuracy and 100% billing recall. Four local tests cover passing and failing quality-gate scenarios.

A separate GitHub Actions workflow is defined for deploying approved model packages. However, the SageMaker pipeline and deployment workflow have not been executed in AWS.

### 3. Foundation-model safety

Detected sensitive information is masked before complaint text is sent to the classifier or foundation model. Model responses are validated for expected fields and values, with safety checks before downstream use. Low-confidence classifications are routed for manual review. Foundation-model failures do not proceed as successful analyses.

PII detection uses regular expressions and format checks; it cannot guarantee detection of every identifier. The original complaint is stored in S3 before masking, so production use requires carefully reviewed access controls and retention policies. Local tests cover masking, output validation, mock inference and failure scenarios. A live Bedrock invocation has not been demonstrated.

### 4. Deployment, authentication and rollback

The custom serving container supports health checks and versioned inference. Local container tests verify inference and malformed-request rejection. The intended SageMaker endpoint uses IAM-based invocation, but authenticated inference against a deployed endpoint has not been verified. Deployment scripts define a CloudFormation-based blue/green update, rollback handling and post-deployment checks; these have not been exercised against live infrastructure.

The foundation-model API Gateway endpoint does not currently configure authentication and requires this control before production use.

### 5. Verification and limitations

Evidence includes model evaluation, container smoke tests, quality-gate tests, foundation-model tests, local integration with the trained classifier, and SAM validation and build results. Bedrock remained mocked during local integration.

No AWS resources were created. CloudFormation validation was blocked by an AWS Organizations service control policy. Consequently, live SageMaker registration, authenticated endpoint inference, GitHub deployment, Bedrock invocation and cloud rollback remain unverified. The submission demonstrates locally tested components and deployment definitions, not a completed end-to-end cloud deployment.
