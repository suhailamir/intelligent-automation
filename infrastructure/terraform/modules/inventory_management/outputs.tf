output "forecast_lambda_arn" {
  value = aws_lambda_function.forecast.arn
}

output "purchase_order_topic_arn" {
  value = aws_sns_topic.purchase_orders.arn
}

output "model_bucket" {
  value = var.model_bucket
}
