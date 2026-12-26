terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }

  # Partial config: the bucket name contains the account id, so it is passed at init:
  #   terraform init -backend-config="bucket=<bootstrap state_bucket output>"
  backend "s3" {
    key          = "konverge/dev/terraform.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true # S3-native state locking, no DynamoDB table needed
  }
}
