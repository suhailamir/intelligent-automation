from __future__ import annotations

import json
import os
from typing import Any, Dict

import httpx

SYSTEM_PROMPT = (
    "You are the Acme Retail support copilot. Reply succinctly, in markdown, and include numbered steps when appropriate."
)


def lambda_handler(event: Dict[str, Any], _context: Any) -> str:
    ticket = event["ticket"]
    intent = event["classification"]["intent"]

    prompt = (
        f"Intent: {intent}\n"
        f"Subject: {ticket['subject']}\n"
        f"Body: {ticket['body']}\n"
        f"Metadata: {json.dumps(ticket.get('metadata', {}))}\n"
        "Compose a response under 6 sentences."
    )

    response = httpx.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        json={
            "model": os.environ.get("DRAFT_MODEL", "gpt-4o-mini"),
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 400,
        },
        timeout=20.0,
    )
    response.raise_for_status()
    payload = response.json()
    return payload["choices"][0]["message"]["content"]
