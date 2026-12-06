# Tools Lambda behind the Gateway (SDD 4, 10.2).
# Day 2 spike: one hello tool, so the role may only write its own logs.

locals {
  tools_function = "${local.prefix}-tools"
}

data "archive_file" "tools" {
  type             = "zip"
  source_file      = "${path.module}/../tools/handler.py"
  output_path      = "${path.module}/../build/tools.zip"
  output_file_mode = "0644" # same bytes whatever machine builds it
}

resource "aws_cloudwatch_log_group" "tools" {
  name              = "/aws/lambda/${local.tools_function}"
  retention_in_days = 7
}

data "aws_iam_policy_document" "tools_trust" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "tools" {
  statement {
    sid       = "OwnLogStreams"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.tools.arn}:*"]
  }
}

resource "aws_iam_role" "tools" {
  name               = local.tools_function
  assume_role_policy = data.aws_iam_policy_document.tools_trust.json
}

resource "aws_iam_role_policy" "tools" {
  name   = "tools"
  role   = aws_iam_role.tools.id
  policy = data.aws_iam_policy_document.tools.json
}

resource "aws_lambda_function" "tools" {
  function_name    = local.tools_function
  role             = aws_iam_role.tools.arn
  filename         = data.archive_file.tools.output_path
  source_code_hash = data.archive_file.tools.output_base64sha256
  handler          = "handler.handler"
  runtime          = "python3.12"
  architectures    = ["arm64"]
  memory_size      = 1024
  timeout          = 60

  depends_on = [aws_iam_role_policy.tools, aws_cloudwatch_log_group.tools]
}
