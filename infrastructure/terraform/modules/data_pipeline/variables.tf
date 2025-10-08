variable "environment" {
  type = string
}

variable "raw_bucket" {
  type = string
}

variable "curated_bucket" {
  type = string
}

variable "event_bus_name" {
  type = string
}

variable "lambda_execution_arn" {
  type = string
}

variable "lambda_code_bucket" {
  type = string
}

variable "lambda_code_prefix" {
  type = string
}
