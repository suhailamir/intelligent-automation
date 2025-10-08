from __future__ import annotations

import csv
import io
import os
from datetime import datetime, timedelta
from typing import Any, Dict

import boto3
from boto3.dynamodb.conditions import Key

SALES_SOURCE_TABLE = os.environ.get("SALES_SOURCE_TABLE")
RAW_BUCKET = os.environ["RAW_BUCKET"]

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    days = int(event.get("historicalDays", 1))
    table = dynamodb.Table(SALES_SOURCE_TABLE)
    start_date = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")

    response = table.query(KeyConditionExpression=Key("record_date").gte(start_date))
    items = response.get("Items", [])

    csv_buffer = io.StringIO()
    if items:
        writer = csv.DictWriter(csv_buffer, fieldnames=items[0].keys())
        writer.writeheader()
        writer.writerows(items)

    if items:
        s3_key = f"sales/raw/{datetime.utcnow():%Y/%m/%d/%H%M%S}.csv"
        s3.put_object(Bucket=RAW_BUCKET, Key=s3_key, Body=csv_buffer.getvalue())
    else:
        s3_key = None

    return {"recordsIngested": len(items), "s3Key": s3_key}
