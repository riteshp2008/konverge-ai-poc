provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project     = var.project
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# Shared secret for the X-API-Key header (stored only in encrypted remote state).
resource "random_password" "api_key" {
  length  = 40
  special = false
}

module "agent_api" {
  source = "../../modules/agent_api"

  name             = "${var.project}-${var.environment}"
  package_path     = var.package_path
  bedrock_model_id = var.bedrock_model_id
  api_key          = random_password.api_key.result

  throttle_rate_limit  = var.throttle_rate_limit
  throttle_burst_limit = var.throttle_burst_limit
}
