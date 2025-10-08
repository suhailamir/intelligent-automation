# Inventory Management Workflow

This workflow learns sales velocity per SKU, predicts stockout risks, and generates purchase order recommendations with safety buffers that consider supplier lead times.

## Components

- **TensorFlow Training Job** – Consumes the curated `sales_daily_features` table, builds an LSTM forecaster, and pushes the SavedModel artifact to S3.
- **Forecast Lambda** – Loads the latest model, scores incoming feature vectors, and publishes reorder recommendations.
- **Automation Topic** – Routes purchase-order messages to ERP connectors or Slack approval workflows.

## Training Pipeline

1. `data_pipeline` publishes a feature set with lagged sales, promotions, and inventory levels.
2. A Step Functions job orchestrates the training script (`model/train.py`) on AWS Batch or SageMaker Processing.
3. After upload, the model version is registered in the ML metadata table (DynamoDB) and marked as production.

## Forecast Inference

- Triggered by EventBridge when new sales metrics land (`DetailType=InventoryFeatureVector`).
- Forecast Lambda calculates reorder points with configurable safety stock buffer.
- If `inventoryOnHand ≤ reorderPoint`, a purchase-order message is sent to the `PURCHASE_ORDER_TOPIC_ARN`.

## Local Testing

```bash
cd workflows/inventory_management/model
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python train.py --model-s3-uri s3://your-bucket/inventory/models/demo
```

Set `AWS_PROFILE` to a sandbox account to push artifacts to a development bucket.
