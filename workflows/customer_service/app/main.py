from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Dict

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class TicketPayload(BaseModel):
    """Schema for inbound help-desk ticket events."""

    ticket_id: str
    subject: str
    body: str
    priority: str
    requester_email: str
    metadata: Dict[str, Any] = {}


class HelpdeskClient:
    """Thin wrapper around the help-desk REST API."""

    def __init__(self) -> None:
        self._base_url = os.environ.get("HELPDESK_API_BASE", "")
        self._api_key = os.environ.get("HELPDESK_API_KEY", "")
        if not self._base_url or not self._api_key:
            raise RuntimeError("Missing help-desk configuration; set HELPDESK_API_* env vars.")

    async def post_private_note(self, ticket_id: str, message: str) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{self._base_url}/tickets/{ticket_id}/notes",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={"body": message, "visibility": "private"},
            )
        if response.status_code >= 400:
            raise RuntimeError(f"Help-desk note failed ({response.status_code}): {response.text}")

    async def escalate_ticket(self, ticket_id: str, queue: str) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.patch(
                f"{self._base_url}/tickets/{ticket_id}",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={"status": "pending", "group": queue},
            )
        if response.status_code >= 400:
            raise RuntimeError(f"Help-desk escalation failed ({response.status_code}): {response.text}")


class LlmRouter:
    """Dispatches prompts to the configured large language model provider."""

    def __init__(self) -> None:
        self._model = os.environ.get("CS_LLM_MODEL", "gpt-4.1-mini")
        self._provider = os.environ.get("CS_LLM_PROVIDER", "openai")
        self._api_key = os.environ.get("CS_LLM_API_KEY", "")
        if not self._api_key:
            raise RuntimeError("Missing CS_LLM_API_KEY environment variable.")

    async def generate_reply(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Call the LLM provider and return a normalised response payload."""
        if self._provider == "openai":
            return await self._call_openai(prompt, context)
        if self._provider == "anthropic":
            return await self._call_anthropic(prompt, context)
        raise ValueError(f"Unsupported LLM provider: {self._provider}")

    async def _call_openai(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": self._model,
                    "messages": [
                        {"role": "system", "content": context["system_prompt"]},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": context.get("temperature", 0.2),
                    "max_tokens": context.get("max_tokens", 512),
                },
            )
        response.raise_for_status()
        payload = response.json()
        message = payload["choices"][0]["message"]["content"]
        return {"answer": message, "confidence": payload["choices"][0].get("finish_reason", "stop")}

    async def _call_anthropic(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": self._model,
                    "max_tokens": context.get("max_tokens", 512),
                    "messages": [
                        {"role": "system", "content": context["system_prompt"]},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
        response.raise_for_status()
        payload = response.json()
        message = "".join(block.get("text", "") for block in payload["content"])
        return {"answer": message, "confidence": payload.get("stop_reason", "stop")}


class TicketOrchestrator:
    """Applies routing logic for inbound tickets, mixing deterministic rules with LLM output."""

    def __init__(self, helpdesk_client: HelpdeskClient, llm_router: LlmRouter) -> None:
        self._helpdesk = helpdesk_client
        self._llm = llm_router
        self._system_prompt = self._load_system_prompt()

    async def handle(self, payload: TicketPayload) -> Dict[str, Any]:
        prompt_ctx = {
            "system_prompt": self._system_prompt,
            "temperature": 0.1,
            "max_tokens": 400,
        }
        prompt = self._build_prompt(payload)
        llm_task = asyncio.create_task(self._llm.generate_reply(prompt, prompt_ctx))
        classification = self._apply_rules(payload)

        llm_response = await llm_task
        response_text = llm_response["answer"]

        await self._helpdesk.post_private_note(
            ticket_id=payload.ticket_id,
            message=f"AI draft reply:\n\n{response_text}",
        )

        if classification["should_escalate"]:
            await self._helpdesk.escalate_ticket(payload.ticket_id, classification["queue"])

        return {
            "ticket_id": payload.ticket_id,
            "draft_response": response_text,
            "classification": classification,
        }

    def _apply_rules(self, payload: TicketPayload) -> Dict[str, Any]:
        """Basic deterministic guardrails to keep the LLM in check."""
        body_lower = payload.body.lower()
        escalations = [
            {"keywords": ("refund", "chargeback"), "queue": "Finance"},
            {"keywords": ("lawsuit", "legal"), "queue": "Legal"},
            {"keywords": ("outage", "major incident"), "queue": "Incident Response"},
        ]
        for rule in escalations:
            if any(keyword in body_lower for keyword in rule["keywords"]):
                return {"should_escalate": True, "reason": "keyword_match", "queue": rule["queue"]}
        if payload.priority.lower() in {"high", "urgent"}:
            return {"should_escalate": True, "reason": "priority", "queue": "Tier2"}
        return {"should_escalate": False, "reason": "auto_resolved", "queue": "virtual_agent"}

    def _build_prompt(self, payload: TicketPayload) -> str:
        metadata_text = json.dumps(payload.metadata, indent=2)
        return (
            f"Ticket subject: {payload.subject}\n"
            f"Customer message:\n{payload.body}\n\n"
            f"Additional context:\n{metadata_text}\n\n"
            "Compose a concise, empathetic reply. If troubleshooting steps are needed, list them."
        )

    def _load_system_prompt(self) -> str:
        prompt_path = os.environ.get(
            "CS_SYSTEM_PROMPT_PATH",
            os.path.join(os.path.dirname(__file__), "system_prompt.txt"),
        )
        with open(prompt_path, "r", encoding="utf-8") as handle:
            return handle.read()


app = FastAPI(title="Customer Service AI Orchestrator")


@app.post("/ticket/ingest", response_class=JSONResponse)
async def ingest_ticket(request: Request) -> JSONResponse:
    body = await request.json()
    try:
        payload = TicketPayload(**body)
    except Exception as error:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=str(error)) from error

    orchestrator = TicketOrchestrator(HelpdeskClient(), LlmRouter())
    result = await orchestrator.handle(payload)
    return JSONResponse(content=result)


@app.get("/healthz", response_class=JSONResponse)
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"})
