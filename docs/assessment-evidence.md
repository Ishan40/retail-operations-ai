# Assessment Evidence Mapping

Project: A Secure AI-Powered Retail Store Operations Support and Issue-Triage System

This document maps the implementation to the Applied AI Deployment assessment criteria. It distinguishes local test evidence from cloud deployment evidence. No AWS application resources were deployed for this submission.

## A. Model Deployment and Inference — 50 marks

| Assessment criterion | Implementation and evidence | Demonstration status |
|---|---|---|
| Automated cloud ML pipeline (10) | `custom-ml/pipeline.yaml` and `custom-ml/scripts/pipeline-definition.py` define the SageMaker training and evaluation pipeline. The pipeline definition is version-controlled. | Configured; not executed in AWS. |
| Evaluation-based registration gate and failure test (10) | Evaluation-based conditional registration logic in the pipeline. Local tests in `custom-ml/tests/test_quality_gate.py`; output in `evidence/quality-gate-tests.txt`. | Gate logic and passing/failing branches tested locally; no live SageMaker pipeline execution. |
| Model registry, versioning and approval (10) | Model package and registration configuration in `custom-ml/registry.yaml` and pipeline definition. Candidate registration is configured for pending manual approval. | Configuration implemented; no live model package registered or approved in AWS. |
| Separate CI/CD deployment workflow (10) | `.github/workflows/deploy-approved.yml`, `custom-ml/scripts/deploy-approved.sh` and `custom-ml/github-deploy-iam.yaml`. | Workflow and IAM configuration implemented; GitHub Actions deployment not executed. |
| Authenticated inference and deployed model verification (7) | `custom-ml/src/serve.py` provides local HTTP inference. The intended SageMaker endpoint uses AWS IAM-based invocation. Container evidence: `evidence/container-smoke-test.txt`. | Local container inference and classifier-to-analysis integration tested; see `evidence/local-classifier-integration.txt`. Local HTTP endpoint is not authenticated; no deployed authenticated SageMaker endpoint was verified. |
| Rollback strategy and verification (2) | Deployment script includes CloudFormation rollback handling and post-deployment verification. Rollback-wait behaviour was tested separately with local test scenarios. | Local rollback-wait scenarios tested separately; no live AWS rollback performed. |

## B. Foundation Model Integration — 40 marks

| Assessment criterion | Implementation and evidence | Demonstration status |
|---|---|---|
| Managed foundation model integration and use-case relevance (10) | `foundation-model/src/analyze/app.py` integrates the Bedrock Converse API through an adapter. Local tests use mock Bedrock mode. | Integration code implemented and mock path tested; successful live Bedrock invocation not demonstrated. |
| Output validation (8) | Structured output parsing and validation in the analysis component, including category and field checks. Evidence: `evidence/foundation-model-tests.txt`. | Tested locally. |
| Sensitive data protection / PII (8) | `foundation-model/src/analyze/pii_protection.py` masks supported identifiers before model inference. Raw complaint data is stored in S3 before masking in the proposed workflow. | Masking-before-inference tested locally. Raw-data storage and retention controls require further hardening. |
| Output safety and guardrails (8) | Output safety checks reject potentially sensitive information and prevent unsafe analysis results from reaching downstream processing. | Tested locally, including unsafe-output rejection. |
| Safe dependency failure (6) | Bedrock dependency failure handling marks analysis as failed and avoids publishing a successful analysis event. | Simulated dependency failure tested locally; no live Bedrock outage test. |

## C. Documentation and Reproducibility — 10 marks

| Assessment criterion | Implementation and evidence | Demonstration status |
|---|---|---|
| Architecture diagram (3) | Architecture diagram and workflow description in the root `README.md`; additional implementation details in `foundation-model/README.md`. | Documented. |
| Repository, configuration and execution instructions (3) | Root README, component READMEs, source code, SAM template, SageMaker pipeline definition, CI/CD workflows, synthetic data and configuration files. | Repository prepared for reproducibility; GitHub Actions execution not verified. |
| Demo and supporting evidence (4) | Local test outputs and build evidence in `evidence/`; technical decision note in `docs/technical-decision-note.md`. | Local evidence captured. A recorded demonstration and live AWS inference are not yet available. |

## Evidence files

- `evidence/quality-gate-tests.txt` — four model registration gate tests.
- `evidence/foundation-model-tests.txt` — 37 tests, 36 passed and one optional local endpoint integration test skipped.
- `evidence/container-smoke-test.txt` — training and serving container build, evaluation and inference smoke test.
- `evidence/local-classifier-integration.txt` — actual local classifier inference integrated with the analysis workflow; Bedrock mocked.
- `evidence/model-evaluation.json` — model evaluation metrics.
- `evidence/sam-validation.txt` — SAM template validation.
- `evidence/sam-build.txt` — successful local SAM build.

## Deployment limitations and honest disclosure

The project was not deployed to AWS. The AWS account's service control policy denied CloudFormation validation, and the account was not upgraded to enable additional permissions. No SageMaker model package, endpoint, Lambda application stack, API Gateway, or other application resources were created.

Consequently, the following have not been demonstrated:
- Execution of the SageMaker pipeline in AWS.
- Live model registration, approval and endpoint deployment.
- Authenticated inference against a deployed SageMaker endpoint.
- Execution of the GitHub Actions deployment workflow.
- Successful live Amazon Bedrock inference.
- Live AWS rollback and post-deployment verification.

The implementation, local tests, container smoke test and SAM build provide evidence of the prototype's design and local behaviour. They should not be interpreted as proof of successful cloud deployment.
