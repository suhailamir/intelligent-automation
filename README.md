# Intelligent Automation Suite

This repository hosts a trio of AI-driven workflows that coordinate customer service, inventory management, and data analysis. The goal is to demonstrate a cloud-ready prototype that connects sales signals to automated downstream actions, while keeping humans in control through clear monitoring and override paths.

## Solution Pillars

1. **Customer Service Triage** – A GPT-powered virtual agent triages help-desk tickets, resolves common issues directly, and escalates complex cases with full context to human agents.
2. **Inventory Automation** – A forecasting model learns sales velocity, predicts stockouts, and triggers purchase requisitions through rule-guarded automations.
3. **Sales Intelligence Pipeline** – A data pipeline ingests raw sales exports, cleans and enriches them, publishes metrics to dashboards, and feeds insights back into the bots and models.

Each workflow is designed as a loosely coupled service that communicates via event streams (Amazon EventBridge) and shared analytics artifacts (AWS Glue tables + Amazon S3). All compute runs serverlessly on AWS Lambda for rapid iteration, while Terraform modules provide reproducible infrastructure.

## Repository Layout

```
intelligent-automation/
├── docs/                     # Cross-workflow architecture & operations guides
├── infrastructure/
│   └── terraform/            # IaC modules for Lambdas, Step Functions, EventBridge, Glue
├── workflows/
│   ├── customer_service/     # Ticket triage bot + help-desk integration
│   ├── inventory_management/ # Demand forecasting + automated purchase order flow
│   └── data_pipeline/        # Sales data cleansing, feature store, metrics publishing
└── README.md                 # This file
```

## Getting Started

1. **Bootstrap environment** – Install Terraform ≥1.5, Python ≥3.10, Node.js ≥18, Docker, and AWS CLI with programmatic credentials (admin or equivalent).
2. **Copy templates** – Duplicate `terraform.tfvars.example` and `workflows/**/config.example.yaml` files, fill secrets (OpenAI/Anthropic API keys, Dialogflow service accounts, help-desk API tokens, database credentials).
3. **Provision cloud stack** – Run `terraform init` and `terraform apply` under `infrastructure/terraform` to create the shared data lake, messaging bus, and core Lambdas.
4. **Deploy workflows** – Use the provided `Makefile` (see `infrastructure/terraform/modules/deployment`) or run the make targets under each workflow to build Docker images, push to ECR, and update Lambda functions via Terraform.
5. **Trigger end-to-end demo** – Upload a sample sales CSV to the raw S3 bucket; EventBridge invokes the pipeline, which updates metrics, nudges the inventory model, and raises contextual replies through the customer service bot.

### Demo Run (Test Data)

- Package Lambda payloads with `make package-customer package-inventory package-data` and sync `dist/` to your artifact bucket.
- Deploy infrastructure via Terraform, then seed the environment: `RAW_BUCKET=<bucket> EVENT_BUS=<bus> make demo-seed` (optionally set `CUSTOMER_API_URL`, `CUSTOMER_API_KEY`).
- Follow `docs/demo-guide.md` for a full walkthrough covering data ingestion, inventory forecasting, and ticket triage using bundled test fixtures.

## Next Steps

- Review `docs/architecture.md` for full diagrams, component boundaries, and event contracts.
- Follow `docs/runbook.md` for day-2 operations, retraining cadence, and rollback procedures.
- Schedule the hand-off session outlined in `docs/handoff-playbook.md` to walk through dashboards, automations, and override paths.
