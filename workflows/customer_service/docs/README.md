# Customer Service Workflow

This workflow deploys a GPT-powered virtual agent that triages incoming help-desk tickets, drafts responses, and escalates high-risk conversations to the right queue. The stack is intentionally modular so that you can swap providers (Dialogflow CX, Amazon Lex, custom GPT endpoints) without refactoring the rest of the pipeline.

## Components

- **Webhook API (FastAPI)** – Receives ticket events from the help-desk, runs deterministic rules, and calls the configured LLM provider for a draft reply.
- **Step Functions State Machine** – Chains the classifier, draft generator, and persistence Lambda functions to guarantee observability and idempotency.
- **EventBridge Bus** – Broadcasts `TicketTriageResult` events that feed the data warehouse and performance dashboards.

## Local Development

```bash
cd workflows/customer_service/app
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Use the `./samples/ticket.json` payload to simulate an inbound ticket and hit `POST http://localhost:8000/ticket/ingest`.

## Deployment

1. Package the FastAPI app into a container image (`make build-webhook`) and deploy behind API Gateway via Terraform.
2. Zip and upload the Lambda functions in `automation/` (`make deploy-lambdas`).
3. Apply `state_machine.asl.json` during Terraform apply to link Lambda ARNs.
4. Configure your help-desk to send ticket-created events to the API Gateway endpoint (ensure OAuth/OIDC signing).

## Observability

- CloudWatch metrics include processing latency, auto-close rate, and escalation counts.
- Step Functions execution history is exported to S3 for auditability.
- EventBridge rule routes `TicketTriageResult` events to the data pipeline for enrichment.
