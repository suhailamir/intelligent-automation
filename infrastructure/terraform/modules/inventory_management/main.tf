locals {
  prefix = "inv-${var.environment}"
}

resource "aws_lambda_function" "forecast" {
  function_name = "${locals.prefix}-forecast"
  runtime       = "python3.11"
  handler       = "lambda_handler.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/inventory/forecast.zip"
  memory_size   = 1024
  timeout       = 20
  environment {
    variables = {
      MODEL_S3_URI              = "s3://${var.model_bucket}/inventory_forecaster/latest"
      EVENT_BUS_NAME            = var.event_bus_name
      PURCHASE_ORDER_TOPIC_ARN  = aws_sns_topic.purchase_orders.arn
      SAFETY_STOCK_BUFFER       = "1.2"
    }
  }
}

resource "aws_sns_topic" "purchase_orders" {
  name = "${locals.prefix}-purchase-orders"
}

resource "aws_cloudwatch_event_rule" "inventory_feature" {
  name        = "${locals.prefix}-feature-rule"
  description = "Triggers inventory forecasting when new features arrive"
  event_bus_name = var.event_bus_name
  event_pattern = jsonencode({
    "detail-type" : ["InventoryFeatureVector"]
  })
}

resource "aws_cloudwatch_event_target" "inventory_feature" {
  rule      = aws_cloudwatch_event_rule.inventory_feature.name
  event_bus_name = var.event_bus_name
  arn       = aws_lambda_function.forecast.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.forecast.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.inventory_feature.arn
}
