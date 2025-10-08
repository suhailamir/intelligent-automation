from __future__ import annotations

from datetime import datetime, timedelta

from airflow import DAG
from airflow.models.baseoperator import chain
from airflow.providers.amazon.aws.operators.lambda_function import LambdaInvokeFunctionOperator
from airflow.providers.amazon.aws.operators.glue import AwsGlueJobOperator

RAW_BUCKET = "{{ var.value.sales_raw_bucket }}"
CURATED_BUCKET = "{{ var.value.sales_curated_bucket }}"

default_args = {
    "owner": "automation-team",
    "depends_on_past": False,
    "email_on_failure": True,
    "email": ["dataops@example.com"],
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="sales_intelligence_pipeline",
    default_args=default_args,
    start_date=datetime(2024, 5, 1),
    schedule_interval="0 * * * *",
    catchup=False,
    tags=["sales", "automation"],
) as dag:
    extract_sales = LambdaInvokeFunctionOperator(
        task_id="extract_sales",
        function_name="{{ var.value.lambda_ingest_sales }}",
        payload={
            "destinationBucket": RAW_BUCKET,
            "historicalDays": 1,
        },
    )

    clean_transform = AwsGlueJobOperator(
        task_id="clean_transform",
        job_name="{{ var.value.glue_clean_job }}",
        script_args={
            "--raw_bucket": RAW_BUCKET,
            "--curated_bucket": CURATED_BUCKET,
            "--schema_path": "s3://{{ var.value.sales_schema_bucket }}/schemas/sales_schema.json",
        },
        wait_for_completion=True,
    )

    publish_metrics = LambdaInvokeFunctionOperator(
        task_id="publish_metrics",
        function_name="{{ var.value.lambda_publish_metrics }}",
        payload={"curatedBucket": CURATED_BUCKET},
    )

    trigger_inventory_features = LambdaInvokeFunctionOperator(
        task_id="trigger_inventory_features",
        function_name="{{ var.value.lambda_create_inventory_features }}",
        payload={"curatedBucket": CURATED_BUCKET},
    )

    chain(extract_sales, clean_transform, publish_metrics, trigger_inventory_features)
