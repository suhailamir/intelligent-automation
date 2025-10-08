# Architecture Overview

This document explains how the three intelligent workflows collaborate to reduce manual touchpoints across customer support, inventory planning, and analytics.

## High-Level Diagram

```
┌─────────────┐     ┌─────────────┐     ┌────────────────┐
│  Help Desk  │ →→→ │ Customer    │ →→→ │ EventBridge Bus │
│ (Zendesk)   │     │ Service AI  │     │ (Shared Events) │
└─────────────┘     └─────────────┘     └────────┬───────┘
                                                 │
                                         ┌───────▼────────┐
                                         │ Data Pipeline  │
                                         │  (Airflow +    │
                                         │   Glue + S3)   │
                                         └───────┬────────┘
                                                 │
                                       ┌─────────▼────────┐
                                       │ Inventory Model  │
                                       │  (TensorFlow)    │
                                       └──────────────────┘
```

- **Customer Service AI** processes help-desk tickets with deterministic guardrails before calling GPT models. Outcomes are emitted as `TicketTriageResult` events.
- **Sales Intelligence Pipeline** ingests raw sales exports, keeps the curated dataset fresh, and produces both KPI metrics and feature vectors.
- **Inventory Forecasting** consumes feature vectors, scores demand, and posts purchase-order recommendations to SNS topics for human or RPA handling.

## Data Flow

1. Sales transactions arrive in S3 (raw bucket) via Lambda ingestion or manual upload.
2. Airflow DAG orchestrates Glue transformations, writing clean Parquet partitions to the curated bucket.
3. Glue crawler updates the Data Catalog; QuickSight dashboards read from curated tables.
4. Lambda publishes derived metrics to EventBridge (`SalesMetricsUpdated`).
5. Customer Service bot subscribes to metrics, enriching reply prompts with recent sales velocity.
6. Inventory Lambda listens for `InventoryFeatureVector` events, scores SKUs, and triggers SNS messages when reorder points are breached.

## Security & Compliance

- IAM roles follow least privilege with dedicated policies per workflow; shared execution role supports Lambda while Glue uses a separate role.
- Secrets (LLM keys, help-desk tokens) live in AWS Secrets Manager and are injected as environment variables during deployment.
- PII is scrubbed during Glue transformation; downstream datasets replace customer identifiers with hashed tokens.

## External Integrations

| Domain | Provider | Touchpoints | Notes |
| --- | --- | --- | --- |
| Help-desk | Zendesk (replaceable) | Webhook → FastAPI, Notes/Escalation REST endpoints | OAuth tokens stored in Secrets Manager; rate limits enforced via API Gateway usage plans. |
| Conversational AI | OpenAI / Anthropic | Chat Completions API over HTTPS | Swap providers by editing Secrets Manager keys and redeploying Lambda layers. |
| Dialogflow CX (optional) | Google Cloud | CX webhook to Step Functions | Use service-account key stored in Secrets Manager; set regional endpoint accordingly. |
| Analytics | Amazon QuickSight | Curated sales dataset | Data source configured via CloudFormation; dashboards referenced in handoff deck. |
| Notifications | Amazon SNS / Slack webhook | Purchase order alerts | SNS topic integrates with Slack or email via subscriptions. |

## Retraining Lifecycle

1. Airflow emits a weekly `ModelRetrainingRequested` event once the curated dataset accumulates a full week of data.
2. Step Functions launches the `model/train.py` script on AWS Batch or SageMaker Processing using the latest curated features.
3. The script uploads the SavedModel to `s3://<model-bucket>/inventory_forecaster/<timestamp>/` and updates the DynamoDB registry.
4. A canary inference job validates MAE/SMAPE metrics against the last 14 days; only if metrics improve does the alias `latest` move forward.
5. Forecast Lambda automatically loads the `latest` alias during its next execution.

## Scaling Considerations

- Lambda functions are provisioned with concurrency limits to avoid API throttling.
- For heavier training workloads, promote `model/train.py` into SageMaker Pipelines or Batch jobs with GPU instances.
- Step Functions enables retries and integrates with CloudWatch alarms for Ops visibility.

## Extensibility

- Add new consumers by attaching EventBridge rules to custom detail-types without modifying producers.
- Additional analytics can be layered via Lake Formation governed tables.
- Swap GPT providers by updating Secrets Manager and redeploying the customer service API container.
