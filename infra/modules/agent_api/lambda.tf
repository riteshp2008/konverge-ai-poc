# The FastAPI app on Lambda (Mangum adapter, see konverge_agent.lambda_handler).

resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${var.name}-api"
  retention_in_days = var.log_retention_days
}

resource "aws_lambda_function" "api" {
  function_name    = "${var.name}-api"
  description      = "Konverge skill agent API (FastAPI via Mangum)"
  role             = aws_iam_role.lambda.arn
  runtime          = var.lambda_runtime
  architectures    = [var.lambda_architecture]
  handler          = "konverge_agent.lambda_handler.handler"
  s3_bucket        = aws_s3_object.package.bucket
  s3_key           = aws_s3_object.package.key
  source_code_hash = local.package_hash
  memory_size      = var.lambda_memory_mb
  timeout          = var.lambda_timeout_s

  environment {
    variables = merge(
      {
        KONVERGE_BEDROCK_MODEL_ID = var.bedrock_model_id
        KONVERGE_API_KEY          = var.api_key
        KONVERGE_DATA_PATH        = "/var/task/data/entities.csv"
        KONVERGE_SKILLS_DIR       = "/var/task/skills"
        KONVERGE_METRICS_LOG_PATH = "" # read-only filesystem; CloudWatch instead
        KONVERGE_LOG_INTERACTIONS = "true"
      },
      var.app_settings,
    )
  }

  logging_config {
    log_format            = "JSON"
    log_group             = aws_cloudwatch_log_group.lambda.name
    application_log_level = "INFO"
    system_log_level      = "WARN"
  }

  depends_on = [aws_iam_role_policy.lambda]
}
