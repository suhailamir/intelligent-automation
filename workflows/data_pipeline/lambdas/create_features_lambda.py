from __future__ import annotations

import io
import json
import os
from datetime import datetime
from typing import Any, Dict

import boto3
import pandas as pd

CURATED_BUCKET = os.environ["CURATED_BUCKET"]
EVENT_BUS_NAME = os.environ["EVENT_BUS_NAME"]

s3 = boto3.client("s3")
eventbridge = boto3.client("events")


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    key = event.get("curatedKey") or _find_latest_parquet()
    if not key:
        return {"status": "noop", "reason": "no curated data"}

    obj = s3.get_object(Bucket=CURATED_BUCKET, Key=key)
    df = pd.read_parquet(obj["Body"])

    features = df.groupby("sku").apply(_build_feature_row).reset_index().rename(columns={"index": "sku"})

    buffer = io.StringIO()
    features.to_csv(buffer, index=False)
    feature_key = f"features/inventory/{datetime.utcnow():%Y/%m/%d/%H%M%S}.csv"
    s3.put_object(Bucket=CURATED_BUCKET, Key=feature_key, Body=buffer.getvalue())

    records = features.to_dict(orient="records")
    for record in records:
        eventbridge.put_events(
            Entries=[
                {
                    "Source": "automation.data_pipeline",
                    "DetailType": "InventoryFeatureVector",
                    "Detail": json.dumps(record, default=str),
                    "EventBusName": EVENT_BUS_NAME,
                }
            ]
        )

    return {"status": "published", "vectors": len(records)}


def _build_feature_row(group: pd.DataFrame) -> pd.Series:
    group = group.sort_values("order_date")
    window = group.tail(7)
    return pd.Series(
        {
            "featureVector": window[["units_sold", "unit_price", "promo_flag", "inventory_level"]]
            .astype(float)
            .values.tolist(),
            "inventoryOnHand": float(group.iloc[-1]["inventory_level"]),
            "supplierLeadTimeDays": float(group.iloc[-1].get("supplier_lead_time", 7)),
        }
    )


def _find_latest_parquet() -> str | None:
    response = s3.list_objects_v2(Bucket=CURATED_BUCKET, Prefix="sales/curated/")
    if "Contents" not in response:
        return None
    objects = sorted(response["Contents"], key=lambda obj: obj["LastModified"], reverse=True)
    for obj in objects:
        if obj["Key"].endswith(".parquet"):
            return obj["Key"]
    return None
