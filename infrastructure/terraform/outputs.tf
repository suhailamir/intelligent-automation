output "event_bus_name" {
  value = module.customer_service.event_bus_name
}

output "raw_sales_bucket" {
  value = module.data_pipeline.raw_bucket
}

output "curated_sales_bucket" {
  value = module.data_pipeline.curated_bucket
}

output "model_artifacts_bucket" {
  value = module.inventory_management.model_bucket
}
