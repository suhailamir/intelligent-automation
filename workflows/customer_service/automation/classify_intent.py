from __future__ import annotations

import json
import os
from typing import Any, Dict

import boto3

BEDROCK_RUNTIME = boto3.client("bedrock-runtime")

PROMPT_TEMPLATE = (
    "Classify the following ticket into one of: billing, shipping, technical, other.\n"
    "If confidence < 0.6 respond with 'other'.\n"
    "Ticket: {body}"
)


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    ticket = event["ticket"]
    prompt = PROMPT_TEMPLATE.format(body=ticket["body"])

    response = BEDROCK_RUNTIME.invoke_model(
        modelId=os.environ.get("CLASSIFIER_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0"),
        body=json.dumps({
            "prompt": prompt,
            "max_tokens": 32,
            "temperature": 0.1,
        }),
        contentType="application/json",
        accept="application/json",
    )
    result = json.loads(response["body"].read())
    intent = result.get("completion", "other").strip().lower()

    return {
        "intent": intent,
        "confidence": 0.65 if intent != "other" else 0.5,
    }
