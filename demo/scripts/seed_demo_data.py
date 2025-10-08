from __future__ import annotations

import argparse
import json
import os
import pathlib
from typing import Any, Dict

import boto3
import httpx

ROOT = pathlib.Path(__file__).resolve().parents[2]
SALES_FILE = ROOT / "demo" / "data" / "sales" / "demo_sales.csv"
TICKET_FILE = ROOT / "workflows" / "customer_service" / "samples" / "ticket.json"


def upload_sales(bucket: str, prefix: str) -> str:
    """Upload demo sales CSV to the raw sales bucket."""
    s3 = boto3.client("s3")
    key = f"{prefix.rstrip('/')}/demo_sales.csv"
    s3.upload_file(str(SALES_FILE), bucket, key)
    print(f"Uploaded {SALES_FILE} to s3://{bucket}/{key}")
    return key


def publish_feature_event(event_bus: str, detail: Dict[str, Any]) -> None:
    """Send a sample feature vector to EventBridge for inventory scoring."""
    client = boto3.client("events")
    client.put_events(
        Entries=[
            {
                "Source": "demo.runner",
                "DetailType": "InventoryFeatureVector",
                "Detail": json.dumps(detail),
                "EventBusName": event_bus,
            }
        ]
    )
    print("Published InventoryFeatureVector demo event.")


def send_ticket(api_url: str, api_key: str | None) -> None:
    """Submit a sample ticket to the customer service API."""
    with open(TICKET_FILE, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    response = httpx.post(api_url.rstrip("/") + "/ticket/ingest", json=payload, headers=headers, timeout=15.0)
    response.raise_for_status()
    print(f"Submitted demo ticket. Response: {response.json()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed demo data for the intelligent automation prototype.")
    parser.add_argument("--raw-bucket", required=True, help="Raw sales S3 bucket name.")
    parser.add_argument("--raw-prefix", default="sales/raw/demo", help="S3 key prefix for demo upload.")
    parser.add_argument("--event-bus", required=True, help="EventBridge bus to publish feature vector.")
    parser.add_argument(
        "--customer-api-url",
        help="Base URL of the deployed customer service API (omit /ticket/ingest).",
    )
    parser.add_argument(
        "--customer-api-key",
        help="Optional API key/bearer token for the customer API request.",
    )
    parser.add_argument(
        "--skip-ticket",
        action="store_true",
        help="Skip sending the sample customer service ticket.",
    )
    args = parser.parse_args()

    upload_sales(args.raw_bucket, args.raw_prefix)
    feature_detail = {
        "sku": "SKU-001",
        "featureVector": [
            [12, 24.99, 0, 340],
            [14, 24.99, 0, 326],
            [18, 22.49, 1, 308],
            [20, 22.49, 1, 288],
            [11, 24.99, 0, 277],
            [9, 24.99, 0, 268],
            [10, 24.99, 0, 258],
        ],
        "inventoryOnHand": 188,
        "supplierLeadTimeDays": 7,
    }
    publish_feature_event(args.event_bus, feature_detail)

    if args.customer_api_url and not args.skip_ticket:
        send_ticket(args.customer_api_url, args.customer_api_key)
    elif not args.customer_api_url:
        print("Skipping ticket submission (no --customer-api-url provided).")


if __name__ == "__main__":
    main()
