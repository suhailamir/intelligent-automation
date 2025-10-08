# Handoff Playbook

Use this guide to run a self-service walkthrough of the automation suite.

## Prerequisites

- AWS CLI configured with credentials to the target environment.
- Access to the help-desk sandbox instance and Dialogflow project.
- Terraform state bucket configured (see `infrastructure/terraform/main.tf`).

## Session Agenda (60 min)

1. **Sales Pipeline Trigger (15 min)**
   - Upload `demo_sales.csv` to `s3://<raw-bucket>/sales/input/`.
   - Watch the Airflow DAG update to success; review Glue job logs.
   - Open the QuickSight dashboard to confirm the new data point.
2. **Inventory Automation (20 min)**
   - Show EventBridge rule firing `InventoryFeatureVector` events.
   - Inspect Lambda logs for reorder calculation.
   - Review SNS notification and demonstrate how to approve/override.
3. **Customer Service Bot (20 min)**
   - Submit test ticket via help-desk API (`samples/ticket.json`).
   - Observe Step Functions execution, review AI draft, and escalate path.
   - Demonstrate toggling automation flag and editing the system prompt.
4. **Q&A / Next Steps (5 min)**
   - Discuss extending automations, governance, and retraining cadence.

## Playbook Artifacts

- `docs/architecture.md` – share ahead of time.
- `docs/runbook.md` – reference for ongoing operations.
- Live dashboards – QuickSight URLs saved in the shared Confluence page.

## Post-Session Tasks

- Grant permanent IAM roles to the operations team.
- Schedule quarterly architecture reviews.
- Collect feedback on automation accuracy and adjust prompts/models accordingly.
