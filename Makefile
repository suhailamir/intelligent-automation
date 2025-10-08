.PHONY: help package-customer package-inventory package-data terraform-init terraform-apply demo-seed

LAMBDA_DIST=dist

help:
	@echo "Targets: package-customer, package-inventory, package-data, terraform-init, terraform-apply, demo-seed"

package-customer:
	@mkdir -p $(LAMBDA_DIST)/customer_service
	@zip -j $(LAMBDA_DIST)/customer_service/classifier.zip workflows/customer_service/automation/classify_intent.py
	@zip -j $(LAMBDA_DIST)/customer_service/generate_draft.zip workflows/customer_service/automation/generate_draft.py
	@zip -j $(LAMBDA_DIST)/customer_service/persist.zip workflows/customer_service/automation/lambda_handler.py

package-inventory:
	@mkdir -p $(LAMBDA_DIST)/inventory
	@zip -j $(LAMBDA_DIST)/inventory/forecast.zip workflows/inventory_management/orchestrator/lambda_handler.py

package-data:
	@mkdir -p $(LAMBDA_DIST)/data_pipeline
	@zip -j $(LAMBDA_DIST)/data_pipeline/ingest.zip workflows/data_pipeline/lambdas/ingest_lambda.py
	@zip -j $(LAMBDA_DIST)/data_pipeline/publish_metrics.zip workflows/data_pipeline/lambdas/publish_metrics_lambda.py
	@zip -j $(LAMBDA_DIST)/data_pipeline/create_features.zip workflows/data_pipeline/lambdas/create_features_lambda.py

terraform-init:
	cd infrastructure/terraform && terraform init

terraform-apply:
	cd infrastructure/terraform && terraform apply

demo-seed:
	@if [ -z "$$RAW_BUCKET" ] || [ -z "$$EVENT_BUS" ]; then \
		echo "Set RAW_BUCKET and EVENT_BUS environment variables (optionally CUSTOMER_API_URL, CUSTOMER_API_KEY)."; \
		exit 1; \
	fi
	python demo/scripts/seed_demo_data.py --raw-bucket $$RAW_BUCKET --event-bus $$EVENT_BUS \
		$${RAW_PREFIX:+--raw-prefix $$RAW_PREFIX} \
		$${CUSTOMER_API_URL:+--customer-api-url $$CUSTOMER_API_URL} \
		$${CUSTOMER_API_KEY:+--customer-api-key $$CUSTOMER_API_KEY}
