from __future__ import annotations

import json
import os
from typing import Any, Dict

import boto3
import httpx

EVENT_BUS = os.environ["EVENT_BUS_NAME"]
HELPDESK_WEBHOOK = os.environ["HELPDESK_WEBHOOK_URL"]

eventbridge = boto3.client("events")


def lambda_handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    """
    Entrypoint for the Step Functions state machine.

    Expected event shape:
        {
          "ticket": {... Zendesk payload ...},
          "llmDraft": "Draft reply text",
          "classification": {...}
        }
    """
    ticket = event["ticket"]
    draft = event["llmDraft"]

    _post_draft_to_helpdesk(ticket["id"], draft)
    _emit_metric(ticket, event["classification"])

    return {
        "status": "delivered",
        "ticketId": ticket["id"],
    }


def _post_draft_to_helpdesk(ticket_id: str, draft: str) -> None:
    payload = {"ticket_id": ticket_id, "draft": draft}
    headers = {"Authorization": f"Bearer {os.environ['HELPDESK_AUTOMATION_TOKEN']}"}
    response = httpx.post(HELPDESK_WEBHOOK, json=payload, headers=headers, timeout=10.0)
    response.raise_for_status()


def _emit_metric(ticket: Dict[str, Any], classification: Dict[str, Any]) -> None:
    eventbridge.put_events(
        Entries=[
            {
                "Source": "automation.customer_service",
                "DetailType": "TicketTriageResult",
                "Detail": json.dumps(
                    {
                        "ticketId": ticket["id"],
                        "priority": ticket.get("priority", "normal"),
                        "classification": classification,
                    }
                ),
                "EventBusName": EVENT_BUS,
            }
        ]
    )
