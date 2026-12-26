variable "name" {
  description = "Name prefix for every resource, e.g. konverge-dev."
  type        = string
}

variable "package_path" {
  description = "Path to the Lambda zip built by scripts/build_lambda.py."
  type        = string
}

variable "bedrock_model_id" {
  description = "Bedrock model or inference-profile id the agent calls."
  type        = string
}

variable "api_key" {
  description = "Shared secret required in the X-API-Key header for /v1/* routes."
  type        = string
  sensitive   = true
}

variable "lambda_runtime" {
  description = "Lambda Python runtime; must match --python-version used to build the package."
  type        = string
  default     = "python3.13"
}

variable "lambda_architecture" {
  description = "arm64 (Graviton, cheaper) or x86_64; must match --arch used to build."
  type        = string
  default     = "arm64"

  validation {
    condition     = contains(["arm64", "x86_64"], var.lambda_architecture)
    error_message = "lambda_architecture must be arm64 or x86_64."
  }
}

variable "lambda_memory_mb" {
  description = "Lambda memory (CPU scales with it)."
  type        = number
  default     = 1024
}

variable "lambda_timeout_s" {
  description = "Lambda timeout. API Gateway HTTP APIs cap integrations at 30 s."
  type        = number
  default     = 30

  validation {
    condition     = var.lambda_timeout_s > 0 && var.lambda_timeout_s <= 30
    error_message = "lambda_timeout_s must be between 1 and 30 (API Gateway limit)."
  }
}

variable "throttle_rate_limit" {
  description = "Steady-state requests per second allowed by API Gateway (cost guardrail)."
  type        = number
  default     = 5
}

variable "throttle_burst_limit" {
  description = "Burst requests allowed by API Gateway."
  type        = number
  default     = 10
}

variable "log_retention_days" {
  description = "CloudWatch log retention."
  type        = number
  default     = 14
}

variable "app_settings" {
  description = "Extra KONVERGE_* environment variables for the app."
  type        = map(string)
  default     = {}
}
