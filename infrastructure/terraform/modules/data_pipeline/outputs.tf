output "raw_bucket" {
  value = var.raw_bucket
}

output "curated_bucket" {
  value = var.curated_bucket
}

output "ingest_lambda_arn" {
  value = aws_lambda_function.ingest_sales.arn
}
