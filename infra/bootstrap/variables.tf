variable "project" {
  description = "Project name, used as a prefix for resource names."
  type        = string
  default     = "konverge"
}

variable "region" {
  description = "AWS region for the state bucket."
  type        = string
  default     = "ap-south-1"
}
