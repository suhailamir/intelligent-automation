from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict

import boto3
import numpy as np
import tensorflow as tf

MODEL_S3_URI = os.environ["MODEL_S3_URI"]
SAFETY_STOCK_BUFFER = float(os.environ.get("SAFETY_STOCK_BUFFER", "1.2"))
EVENT_BUS = os.environ["EVENT_BUS_NAME"]
PURCHASE_ORDER_TOPIC_ARN = os.environ["PURCHASE_ORDER_TOPIC_ARN"]


@dataclass
class ForecastResult:
    sku: str
    reorder_point: float
    projected_days_to_stockout: float


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """
    Expected event detail:
    {
      "sku": "SKU-001",
      "featureVector": [[...]],
      "inventoryOnHand": 188,
      "supplierLeadTimeDays": 7
    }
    """
    model = _load_model()
    features = np.array(event["featureVector"], dtype="float32")
    forecast_units = float(model.predict(features, verbose=0)[0][0])

    inventory_on_hand = float(event["inventoryOnHand"])
    lead_time = float(event.get("supplierLeadTimeDays", 7))

    reorder_point = forecast_units * lead_time * SAFETY_STOCK_BUFFER
    days_to_stockout = inventory_on_hand / max(forecast_units, 1.0)
    result = ForecastResult(
        sku=event["sku"],
        reorder_point=reorder_point,
        projected_days_to_stockout=days_to_stockout,
    )

    _emit_forecast(result)

    if inventory_on_hand <= reorder_point:
        _raise_purchase_order(event["sku"], reorder_point)

    return {
        "sku": result.sku,
        "reorderPoint": result.reorder_point,
        "projectedDaysToStockout": result.projected_days_to_stockout,
    }


def _load_model() -> tf.keras.Model:
    local_dir = "/tmp/inventory_model"
    if not os.path.exists(local_dir):
        os.makedirs(local_dir, exist_ok=True)
        _download_dir(MODEL_S3_URI, local_dir)
    return tf.keras.models.load_model(local_dir, compile=False)


def _download_dir(s3_uri: str, local_dir: str) -> None:
    bucket, prefix = s3_uri.replace("s3://", "").split("/", 1)
    s3 = boto3.client("s3")
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            target = os.path.join(local_dir, os.path.relpath(obj["Key"], prefix))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            s3.download_file(bucket, obj["Key"], target)


def _emit_forecast(result: ForecastResult) -> None:
    eventbridge = boto3.client("events")
    eventbridge.put_events(
        Entries=[
            {
                "Source": "automation.inventory",
                "DetailType": "InventoryForecast",
                "Detail": json.dumps(result.__dict__),
                "EventBusName": EVENT_BUS,
            }
        ]
    )


def _raise_purchase_order(sku: str, reorder_point: float) -> None:
    sns = boto3.client("sns")
    message = {
        "sku": sku,
        "recommendedOrderQuantity": int(reorder_point),
        "reason": "Projected stockout within lead time window",
    }
    sns.publish(TopicArn=PURCHASE_ORDER_TOPIC_ARN, Message=json.dumps(message))
