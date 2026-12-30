# Technical Decision Note
## A Secure AI-Powered Retail Store Operations Support and Issue-Triage System

### 1. Architecture and design decisions

The prototype uses a hybrid architecture to classify and analyse retail store support requests. A custom text-classification model predicts one of four operational categories: billing, delivery, service or technical. Amazon Bedrock is intended to provide further analysis, including summaries, urgency assessment and recommended actions. This separates predictable category classification from broader language understanding.

The custom model uses TF-IDF features and logistic regression. Synthetic retail support data is used to avoid exposing real customer information. The foundation-model component uses an event-driven AWS design with Lambda, S3, EventBridge and DynamoDB. The implementation supports mock Bedrock mode for local testing.

### 2. Model evaluation and release control

The pipeline definition separates training, evaluation and conditional model registration. The evaluation gate checks billing recall against a configurable minimum threshold of 0.50. A passing candidate is configured for registration with `PendingManualApproval`, keeping approval separate from model evaluation.

The local evaluation used 160 synthetic records: 120 for training and 40 for testing. It achieved 87.5% accuracy and 100% billing recall. Four local quality-gate tests cover passing and failing evaluation scenarios.

The repository defines a separate GitHub Actions deployment workflow for approved model packages. However, neither the SageMaker pipeline nor the GitHub deployment workflow has been executed in AWS. No live model package has been registered or endpoint deployed.

### 3. Foundation-model safety

The analysis workflow masks detected sensitive information before sending complaint text to the classifier or foundation model. It validates model responses, checks expected categories and output fields, and applies safety checks before results are used downstream. Low-confidence classification results are routed for manual review. Foundation-model dependency failures are handled without proceeding as if analysis had succeeded.

The masking implementation uses regular expressions and format checks. It is not guaranteed to detect every personal identifier. In addition, the original complaint is stored in S3 before masking; encryption is configured, but production deployment would require carefully reviewed access controls and retention policies.

Local tests exercise the mock Bedrock path, output validation, sensitive-data handling and failure scenarios. A successful live Bedrock invocation has not been demonstrated.

### 4. Deployment, authentication and rollback

The custom-model serving container supports health checks and versioned inference. Local container tests verify successful inference and rejection of malformed requests. The local HTTP endpoint is not authenticated; the intended deployed SageMaker endpoint relies on AWS IAM-based invocation. Authenticated inference against a deployed endpoint has not been verified.

The deployment scripts define a CloudFormation-based blue/green endpoint update, rollback handling and post-deployment verification. Rollback-wait behaviour was tested locally. No live deployment or rollback was performed.

The foundation-model SAM template defines the serverless workflow, but its API Gateway endpoint does not currently configure authentication. This must be addressed before production use.

### 5. Verification and limitations

Local evidence includes model evaluation, container smoke tests, quality-gate tests, foundation-model unit tests, local classifier-to-analysis integration, and SAM validation and build results. The local classifier integration test used the trained model; Bedrock remained mocked.

AWS deployment was not performed. CloudFormation validation was blocked by an AWS Organizations service control policy. No AWS resources were created. Consequently, live SageMaker registration, authenticated endpoint inference, GitHub deployment, Bedrock invocation and cloud rollback remain unverified.

The prototype demonstrates the implementation and local testing of the main workflows, but it does not claim successful end-to-end cloud deployment. These cloud-specific capabilities require an authorised AWS environment and further verification.
