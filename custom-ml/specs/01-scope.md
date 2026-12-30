# Scope

Develop a retail store operations support and issue-triage prototype using a custom text-classification model and a complementary foundation-model analysis workflow.

The custom ML component classifies synthetic retail operational requests into four categories: billing, delivery, service and technical. It uses TF-IDF and logistic regression, with deterministic stratified training and evaluation splits.

The ML deployment workflow uses a native SageMaker Pipeline to train a candidate, evaluate it against a held-out dataset, apply a minimum billing-recall quality gate, and register passing candidates with pending manual approval. A separate GitHub Actions workflow deploys the exact approved package to a SageMaker AI real-time CPU endpoint.

The local ML path supports training, packaging, HTTP inference and simulated routing decisions. The AWS path demonstrates managed training, evaluation, conditional registration, manual approval, authenticated endpoint invocation and a blue/green rollback strategy.

The complementary foundation-model component analyses operational requests to generate summaries, urgency and sentiment assessments, and recommended actions. It includes PII masking before model inference, output validation, protection against sensitive information in generated responses, and safe handling of dependency failures.

Both components use synthetic retail operations examples. Their integration and deployment status must be documented according to what has actually been implemented and tested.

The project reuses the lecturer-provided workshop architecture and deployment patterns while adding the retail use case, dataset adaptation, validation controls and related implementation work.

EventBridge, DynamoDB, automated retraining and automated monitoring jobs remain extensions unless explicitly implemented and demonstrated.