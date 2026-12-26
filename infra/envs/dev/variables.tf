variable "project" {
  description = "Project name prefix."
  type        = string
  default     = "konverge"
}

variable "environment" {
  description = "Environment name."
  type        = string
  default     = "dev"
}

variable "region" {
  description = "AWS region (must offer the Bedrock model on demand)."
  type        = string
  default     = "ap-south-1"
}

variable "bedrock_model_id" {
  description = "Bedrock model the agent calls."
  type        = string
  default     = "openai.gpt-oss-120b-1:0"
}

variable "package_path" {
  description = "Lambda package built by scripts/build_lambda.py (relative to this directory)."
  type        = string
  default     = "../../../build/lambda.zip"
}

variable "throttle_rate_limit" {
  description = "API Gateway steady-state requests per second."
  type        = number
  default     = 5
}

variable "throttle_burst_limit" {
  description = "API Gateway burst limit."
  type        = number
  default     = 10
}
