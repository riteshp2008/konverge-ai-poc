output "api_url" {
  description = "Base URL of the deployed API."
  value       = aws_apigatewayv2_stage.default.invoke_url
}

output "lambda_function_name" {
  description = "Lambda function name (for logs and manual invokes)."
  value       = aws_lambda_function.api.function_name
}

output "lambda_log_group" {
  description = "CloudWatch log group with app and interaction logs."
  value       = aws_cloudwatch_log_group.lambda.name
}
