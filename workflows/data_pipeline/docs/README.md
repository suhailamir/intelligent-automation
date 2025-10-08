# Sales Intelligence Pipeline

This pipeline ingests sales transactions, validates schema, enriches with product metadata, and publishes curated metrics consumed by the customer-service and inventory workflows.

## Orchestration

- **Airflow DAG** (`sales_pipeline.py`) runs hourly, pulling fresh transactions and orchestrating downstream transformations.
- **AWS Glue Job** standardises raw CSV or JSON exports into Parquet, applies the JSON schema, and writes partitioned data to the curated bucket (`s3://.../sales/curated/`).
- **Lambda Publishers** calculate KPI aggregates (GMV, AOV, fill rate) and push them to both QuickSight dashboards and EventBridge for real-time consumers.

## Data Contracts

- Raw events must satisfy `schemas/sales_schema.json`.
- Curated dataset exposes:
  - `sales_daily_metrics` (partitioned by `date`)
  - `inventory_feature_vectors` (one record per SKU/day with lag features)

## Local Simulation

1. Spin up `astro dev start` or LocalStack to mimic S3 and EventBridge.
2. Airflow environment variables in `.env` should match `terraform.tfvars`.
3. Use `tests/sample_data/` to drop CSVs into `raw/` and confirm the DAG populates `curated/`.

## Downstream Feeds

- Customer Service workflow consumes rolling 7-day sales velocity per ticket SKU to personalise replies.
- Inventory workflow ingests the `inventory_feature_vectors` table to forecast demand.
