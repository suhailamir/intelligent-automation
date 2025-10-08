from __future__ import annotations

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
    latest_key = event.get("curatedKey") or _find_latest_parquet()
    if not latest_key:
        return {"status": "noop", "reason": "no curated data"}

    obj = s3.get_object(Bucket=CURATED_BUCKET, Key=latest_key)
    df = pd.read_parquet(obj["Body"])
    if "revenue" not in df.columns:
        df["revenue"] = df["units_sold"] * df.get("unit_price", 0)

    summary = (
        df.groupby("sku")
        .agg(units_sold=("units_sold", "sum"), revenue=("revenue", "sum"))
        .reset_index()
    )

    detail = {
        "generatedAt": datetime.utcnow().isoformat(),
        "metrics": summary.to_dict(orient="records"),
    }

    eventbridge.put_events(
        Entries=[
            {
                "Source": "automation.data_pipeline",
                "DetailType": "SalesMetricsUpdated",
                "Detail": json.dumps(detail, default=str),
                "EventBusName": EVENT_BUS_NAME,
            }
        ]
    )

    return {"status": "published", "records": len(summary)}


def _find_latest_parquet() -> str | None:
    response = s3.list_objects_v2(Bucket=CURATED_BUCKET, Prefix="sales/curated/")
    if "Contents" not in response:
        return None
    objects = sorted(response["Contents"], key=lambda obj: obj["LastModified"], reverse=True)
    for obj in objects:
        if obj["Key"].endswith(".parquet"):
            return obj["Key"]
    return None
