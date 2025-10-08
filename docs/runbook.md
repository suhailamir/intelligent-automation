# Operations Runbook

This runbook captures the routine and emergency procedures for the Intelligent Automation Suite.

## Daily Checks

- Confirm the Airflow DAG `sales_intelligence_pipeline` ran in the last hour and succeeded.
- Inspect CloudWatch metrics `TicketTriageErrors` and `InventoryForecastLatency` for anomalies.
- Review SNS `purchase-orders` topic for messages awaiting approval.

## Weekly Tasks

1. Validate that Glue partitions were created for each day; run `MSCK REPAIR TABLE` if necessary.
2. Trigger the inventory model retraining Step Functions workflow (or wait for scheduled Sunday cron).
3. Rotate GPT API keys every 30 days and update Secrets Manager entries.

## Incident Response

### Customer Service Failures
- Check Step Functions execution history (`cs-<env>-triage`).
- If LLM requests fail, fall back to the pre-approved macro responses stored in the help-desk.
- Toggle the feature flag `CS_AUTOMATION_ENABLED=false` (SSM Parameter Store) to pause automations.

### Inventory Alerts
- When `ProjectedDaysToStockout` < 2, the SNS topic sends PagerDuty alerts.
- Use the `inventory_forecast` dashboard in QuickSight to verify whether the trend is real.
- If the model is misbehaving, deploy the previous SavedModel version stored under `s3://.../models/history/` and re-run scoring.

### Data Pipeline Backlog
- Check Glue job logs; re-run the failed job from the console.
- If raw files are malformed, quarantine them to `s3://.../raw/quarantine/` and notify Sales Ops.
- The Airflow DAG supports `catchup`; backfill by setting `catchup=True` temporarily.

## Access Management

- Developers assume the `AutomationDeveloper` IAM role with read/write to dev buckets.
- Operators assume `AutomationOperator` role with permissions to rerun workflows and view logs, but not alter IaC.
- Production deployments require CodePipeline approvals from both Data and Support leads.

## Observability

- Centralised dashboards (CloudWatch + QuickSight) track SLA metrics: time-to-first-response, auto-resolve %, forecast MAE.
- All Lambda and Step Functions logs are shipped to Amazon OpenSearch for long-term retention.
- Enable X-Ray tracing on API Gateway + Lambda for end-to-end latency tracking.
