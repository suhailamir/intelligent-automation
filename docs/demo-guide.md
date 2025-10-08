# Demo Guide

Use this playbook to deploy the prototype in a sandbox AWS account and drive the end-to-end automation flow with the bundled test data.

## Prerequisites

- Terraform ≥ 1.5, Python ≥ 3.10, and AWS CLI configured with administrator-equivalent credentials.
- S3 bucket to host Lambda artifacts (`lambda_code_bucket`) and Terraform state bucket (update in `infrastructure/terraform/main.tf`).
- Secrets (OpenAI/Anthropic key, help-desk tokens) stored in AWS Secrets Manager or parameter store.

## 1. Package Lambda Artifacts

```bash
make package-customer package-inventory package-data
aws s3 sync dist/ s3://<lambda_code_bucket>/automation/
```

## 2. Configure Terraform Variables

```bash
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
# edit terraform.tfvars with aws_region, environment, lambda_code_bucket/prefix
terraform init
terraform apply
```

Outputs include the shared EventBridge bus and S3 buckets (`raw_sales_bucket`, `curated_sales_bucket`).

## 3. Seed Demo Data

```bash
cd ../..
python -m venv .venv && source .venv/bin/activate
pip install boto3 httpx
python demo/scripts/seed_demo_data.py \
  --raw-bucket <raw_sales_bucket> \
  --event-bus <event_bus_name> \
  --customer-api-url https://<api-gateway-id>.execute-api.<region>.amazonaws.com/prod \
  --customer-api-key <optional-token>
```

What happens:
- Uploads `demo/data/sales/demo_sales.csv` to the raw bucket (triggers Glue + Airflow pipeline).
- Publishes an `InventoryFeatureVector` event to EventBridge to kick off forecasting.
- Optionally posts the sample ticket payload to the customer service webhook.

## 4. Observe the Automation

- **Airflow/Glue**: Confirm the `sales_intelligence_pipeline` DAG run and Glue job succeeded.
- **Inventory Automation**: Check Lambda logs and SNS topic for reorder recommendations.
- **Customer Service**: Inspect Step Functions execution and help-desk sandbox for the AI drafted reply.

## 5. Clean Up

After the demo, disable integrations and destroy the stack:

```bash
cd infrastructure/terraform
terraform destroy
```

You can rerun the seeding script at any time to refresh the demo scenario.
