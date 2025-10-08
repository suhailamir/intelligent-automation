locals {
  prefix = "cs-${var.environment}"
}

resource "aws_lambda_function" "classifier" {
  function_name = "${locals.prefix}-classifier"
  runtime       = "python3.11"
  handler       = "classify_intent.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/customer_service/classifier.zip"
  timeout       = 10
  memory_size   = 512
}

resource "aws_lambda_function" "draft_generator" {
  function_name = "${locals.prefix}-draft"
  runtime       = "python3.11"
  handler       = "generate_draft.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/customer_service/generate_draft.zip"
  timeout       = 20
  memory_size   = 1024
  environment {
    variables = {
      EVENT_BUS_NAME = var.event_bus_name
    }
  }
}

resource "aws_lambda_function" "persist" {
  function_name = "${locals.prefix}-persist"
  runtime       = "python3.11"
  handler       = "lambda_handler.lambda_handler"
  role          = var.lambda_execution_arn
  s3_bucket     = var.lambda_code_bucket
  s3_key        = "${var.lambda_code_prefix}/customer_service/persist.zip"
  timeout       = 10
  memory_size   = 512
  environment {
    variables = {
      EVENT_BUS_NAME = var.event_bus_name
    }
  }
}

resource "aws_sfn_state_machine" "triage" {
  name     = "${locals.prefix}-triage"
  role_arn = aws_iam_role.state_machine.arn
  definition = templatefile("${path.module}/state_machine.asl.json", {
    classify_intent_lambda_arn = aws_lambda_function.classifier.arn
    generate_draft_lambda_arn  = aws_lambda_function.draft_generator.arn
    persist_lambda_arn         = aws_lambda_function.persist.arn
  })
}

resource "aws_iam_role" "state_machine" {
  name               = "${locals.prefix}-sfn-role"
  assume_role_policy = data.aws_iam_policy_document.sfn_assume.json
}

data "aws_iam_policy_document" "sfn_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["states.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy" "sfn_policy" {
  name   = "${locals.prefix}-sfn-policy"
  role   = aws_iam_role.state_machine.id
  policy = data.aws_iam_policy_document.sfn_policy.json
}

data "aws_iam_policy_document" "sfn_policy" {
  statement {
    actions = [
      "lambda:InvokeFunction"
    ]
    resources = [
      aws_lambda_function.classifier.arn,
      aws_lambda_function.draft_generator.arn,
      aws_lambda_function.persist.arn
    ]
  }
}
