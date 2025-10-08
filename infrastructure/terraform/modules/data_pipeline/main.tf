locals {
  prefix = "dp-${var.environment}"
}

resource "aws_lambda_function" "ingest_sales" {
  function_name = "${locals.prefix}-ingest"
  runtime       = "python3.11"
  handler       = "lambda_handler.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/data_pipeline/ingest.zip"
  timeout       = 20
  memory_size   = 512
  environment {
    variables = {
      RAW_BUCKET = var.raw_bucket
    }
  }
}

resource "aws_glue_job" "clean_sales" {
  name     = "${locals.prefix}-clean"
  role_arn = aws_iam_role.glue_role.arn
  command {
    name            = "glueetl"
    script_location = "s3://${var.raw_bucket}/scripts/clean_sales.py"
    python_version  = "3"
  }
  default_arguments = {
    "--job-language" : "python"
    "--raw_bucket" : var.raw_bucket
    "--curated_bucket" : var.curated_bucket
  }
  max_capacity = 2
}

resource "aws_lambda_function" "publish_metrics" {
  function_name = "${locals.prefix}-metrics"
  runtime       = "python3.11"
  handler       = "lambda_handler.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/data_pipeline/publish_metrics.zip"
  timeout       = 15
  memory_size   = 512
  environment {
    variables = {
      CURATED_BUCKET = var.curated_bucket
      EVENT_BUS_NAME = var.event_bus_name
    }
  }
}

resource "aws_lambda_function" "create_inventory_features" {
  function_name = "${locals.prefix}-features"
  runtime       = "python3.11"
  handler       = "lambda_handler.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/data_pipeline/create_features.zip"
  timeout       = 15
  memory_size   = 512
  environment {
    variables = {
      CURATED_BUCKET   = var.curated_bucket
      EVENT_BUS_NAME   = var.event_bus_name
    }
  }
}

resource "aws_cloudwatch_event_rule" "raw_sales_ingest" {
  name        = "${locals.prefix}-raw-sales"
  description = "Triggers when sales files land in S3"
  event_pattern = jsonencode({
    "source" : ["aws.s3"],
    "detail-type" : ["Object Created"],
    "detail" : {
      "bucket" : {
        "name" : [var.raw_bucket]
      }
    }
  })
}

resource "aws_cloudwatch_event_target" "raw_sales_route" {
  rule = aws_cloudwatch_event_rule.raw_sales_ingest.name
  arn  = aws_lambda_function.publish_metrics.arn
}

resource "aws_lambda_permission" "allow_raw_sales_event" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.publish_metrics.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.raw_sales_ingest.arn
}

resource "aws_iam_role" "glue_role" {
  name               = "${locals.prefix}-glue-role"
  assume_role_policy = data.aws_iam_policy_document.glue_assume.json
}

data "aws_iam_policy_document" "glue_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["glue.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "glue_policy" {
  name   = "${locals.prefix}-glue-policy"
  role   = aws_iam_role.glue_role.id
  policy = data.aws_iam_policy_document.glue_policy.json
}

resource "aws_iam_role_policy_attachment" "glue_service" {
  role       = aws_iam_role.glue_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

data "aws_iam_policy_document" "glue_policy" {
  statement {
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:ListBucket"
    ]
    resources = [
      "arn:aws:s3:::${var.raw_bucket}",
      "arn:aws:s3:::${var.raw_bucket}/*",
      "arn:aws:s3:::${var.curated_bucket}",
      "arn:aws:s3:::${var.curated_bucket}/*"
    ]
  }
}
