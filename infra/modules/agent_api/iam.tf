# Least-privilege execution role: write its own logs, invoke the configured model.

locals {
  # "apac.openai.gpt-oss-..." style ids are cross-region inference profiles.
  geo_prefixes      = ["us.", "eu.", "apac.", "in.", "jp.", "au.", "ca.", "global."]
  is_inference_prof = length([for p in local.geo_prefixes : p if startswith(var.bedrock_model_id, p)]) > 0
  base_model_id     = local.is_inference_prof ? join(".", slice(split(".", var.bedrock_model_id), 1, length(split(".", var.bedrock_model_id)))) : var.bedrock_model_id

  bedrock_resources = concat(
    # An inference profile may route to the base model in any region of its geography.
    ["arn:aws:bedrock:${local.is_inference_prof ? "*" : local.region}::foundation-model/${local.base_model_id}"],
    local.is_inference_prof ? ["arn:aws:bedrock:${local.region}:${local.account_id}:inference-profile/${var.bedrock_model_id}"] : [],
  )
}

data "aws_iam_policy_document" "assume_lambda" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda" {
  name               = "${var.name}-api-lambda"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

data "aws_iam_policy_document" "lambda" {
  statement {
    sid       = "WriteOwnLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.lambda.arn}:*"]
  }

  statement {
    sid       = "InvokeAgentModel"
    actions   = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]
    resources = local.bedrock_resources
  }
}

resource "aws_iam_role_policy" "lambda" {
  name   = "${var.name}-api-lambda"
  role   = aws_iam_role.lambda.id
  policy = data.aws_iam_policy_document.lambda.json
}
