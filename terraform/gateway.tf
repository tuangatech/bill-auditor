# AgentCore Gateway: the tools over MCP, IAM-signed requests only (SDD 7.1, 10.2).

locals {
  gateway_name = "${local.prefix}-gateway"
}

data "aws_iam_policy_document" "gateway_trust" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["bedrock-agentcore.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }

    condition {
      test     = "ArnLike"
      variable = "aws:SourceArn"
      values   = ["arn:aws:bedrock-agentcore:${var.region}:${local.account_id}:gateway/${local.gateway_name}-*"]
    }
  }
}

data "aws_iam_policy_document" "gateway" {
  statement {
    sid       = "InvokeToolsFunction"
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.tools.arn]
  }
}

resource "aws_iam_role" "gateway" {
  name               = local.gateway_name
  assume_role_policy = data.aws_iam_policy_document.gateway_trust.json
}

resource "aws_iam_role_policy" "gateway" {
  name   = "gateway"
  role   = aws_iam_role.gateway.id
  policy = data.aws_iam_policy_document.gateway.json
}

resource "aws_bedrockagentcore_gateway" "tools" {
  name            = local.gateway_name
  role_arn        = aws_iam_role.gateway.arn
  protocol_type   = "MCP"
  authorizer_type = "AWS_IAM" # never NONE (SDD 7.1)

  depends_on = [aws_iam_role_policy.gateway]
}

resource "aws_bedrockagentcore_gateway_target" "tools" {
  name               = "tools" # MCP clients see tools as tools___<name>
  gateway_identifier = aws_bedrockagentcore_gateway.tools.gateway_id

  credential_provider_configuration {
    gateway_iam_role {}
  }

  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.tools.arn

        tool_schema {
          inline_payload {
            name        = "hello"
            description = "Say hello. Can wait or fail on request, for testing."

            input_schema {
              type = "object"

              property {
                name        = "delay_seconds"
                type        = "integer"
                description = "Seconds to wait before answering, 0 to 55."
              }

              property {
                name        = "fail"
                type        = "boolean"
                description = "Fail instead of answering."
              }
            }
          }
        }
      }
    }
  }
}
