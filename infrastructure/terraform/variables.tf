variable "aws_region" {
  description = "AWS region for deployment."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Short environment tag (e.g. dev, staging, prod)."
  type        = string
  default     = "dev"
}

variable "lambda_code_bucket" {
  description = "S3 bucket that stores packaged Lambda artifacts."
  type        = string
}

variable "lambda_code_prefix" {
  description = "S3 prefix that stores packaged Lambda artifacts."
  type        = string
  default     = "artifacts"
}
