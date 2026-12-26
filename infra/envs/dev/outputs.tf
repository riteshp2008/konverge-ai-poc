output "api_url" {
  description = "Set as KONVERGE_API_BASE_URL for the dashboard."
  value       = module.agent_api.api_url
}

output "api_key" {
  description = "Set as KONVERGE_API_KEY for the dashboard. Read with: terraform output -raw api_key"
  value       = random_password.api_key.result
  sensitive   = true
}

output "lambda_function_name" {
  value = module.agent_api.lambda_function_name
}

output "lambda_log_group" {
  value = module.agent_api.lambda_log_group
}
