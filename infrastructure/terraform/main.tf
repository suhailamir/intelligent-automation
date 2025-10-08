terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.42"
    }
  }

  backend "s3" {
    bucket = "CHANGE_ME-terraform-state"
    key    = "intelligent-automation/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
}

locals {
  project        = "intelligent-automation"
  event_bus_name = "${local.project}-event-bus"
}

resource "aws_s3_bucket" "raw_sales" {
  bucket = "${local.project}-${var.environment}-raw-sales"
}

resource "aws_s3_bucket" "curated_sales" {
  bucket = "${local.project}-${var.environment}-curated-sales"
}

resource "aws_s3_bucket" "model_artifacts" {
  bucket = "${local.project}-${var.environment}-models"
}

resource "aws_iam_role" "lambda_execution" {
  name               = "${local.project}-${var.environment}-lambda"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_extended" {
  name   = "${local.project}-${var.environment}-lambda-extended"
  role   = aws_iam_role.lambda_execution.id
  policy = data.aws_iam_policy_document.lambda_extended.json
}

data "aws_iam_policy_document" "lambda_extended" {
  statement {
    actions   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
    resources = [
      aws_s3_bucket.raw_sales.arn,
      "${aws_s3_bucket.raw_sales.arn}/*",
      aws_s3_bucket.curated_sales.arn,
      "${aws_s3_bucket.curated_sales.arn}/*",
      aws_s3_bucket.model_artifacts.arn,
      "${aws_s3_bucket.model_artifacts.arn}/*"
    ]
  }

  statement {
    actions   = ["events:PutEvents"]
    resources = [aws_cloudwatch_event_bus.automation.arn]
  }

  statement {
    actions   = ["sns:Publish"]
    resources = [module.inventory_management.purchase_order_topic_arn]
  }
}

resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${local.project}-${var.environment}"
  retention_in_days = 14
}

resource "aws_cloudwatch_event_bus" "automation" {
  name = local.event_bus_name
}

module "customer_service" {
  source = "./modules/customer_service"

  environment         = var.environment
  event_bus_name      = local.event_bus_name
  lambda_execution_arn = aws_iam_role.lambda_execution.arn
  lambda_code_bucket   = var.lambda_code_bucket
  lambda_code_prefix   = var.lambda_code_prefix
}

module "inventory_management" {
  source = "./modules/inventory_management"

  environment          = var.environment
  event_bus_name       = local.event_bus_name
  model_bucket         = aws_s3_bucket.model_artifacts.bucket
  lambda_execution_arn = aws_iam_role.lambda_execution.arn
  lambda_code_bucket   = var.lambda_code_bucket
  lambda_code_prefix   = var.lambda_code_prefix
}

module "data_pipeline" {
  source = "./modules/data_pipeline"

  environment            = var.environment
  raw_bucket             = aws_s3_bucket.raw_sales.bucket
  curated_bucket         = aws_s3_bucket.curated_sales.bucket
  lambda_execution_arn   = aws_iam_role.lambda_execution.arn
  event_bus_name         = local.event_bus_name
  lambda_code_bucket     = var.lambda_code_bucket
  lambda_code_prefix     = var.lambda_code_prefix
}
