# AgentCore Runtime with direct code deployment (SDD 9.2, 10.2).
# Day 2 spike: a hello agent. The role may call the Gateway and the LLM model, and
# write its own logs.

locals {
  runtime_name = "${replace(local.prefix, "-", "_")}_agent" # hyphens are not allowed
  agent_zip    = "${path.module}/../build/agent.zip"        # scripts/build_agent.py
  # The hash is part of the object key, so new code gives the runtime a new version.
  agent_zip_hash = try(filemd5(local.agent_zip), "not-built")
  runtime_logs   = "arn:aws:logs:${var.region}:${local.account_id}:log-group:/aws/bedrock-agentcore/runtimes/${local.runtime_name}-*"
}

resource "aws_s3_object" "agent_code" {
  bucket      = aws_s3_bucket.data.id
  key         = "code/agent-${local.agent_zip_hash}.zip"
  source      = local.agent_zip
  source_hash = local.agent_zip_hash

  lifecycle {
    # Upload the new package and repoint the runtime before the old one is removed.
    create_before_destroy = true

    precondition {
      condition     = fileexists(local.agent_zip)
      error_message = "build/agent.zip is missing: run python scripts/build_agent.py first."
    }
  }
}

data "aws_iam_policy_document" "runtime_trust" {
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
      values   = ["arn:aws:bedrock-agentcore:${var.region}:${local.account_id}:*"]
    }
  }
}

data "aws_iam_policy_document" "runtime" {
  statement {
    sid       = "InvokeToolsGateway"
    actions   = ["bedrock-agentcore:InvokeGateway"]
    resources = [aws_bedrockagentcore_gateway.tools.gateway_arn]
  }

  statement {
    sid       = "InvokeModel"
    actions   = ["bedrock:InvokeModel"] # the agent does not stream
    resources = ["arn:aws:bedrock:${var.region}::foundation-model/${var.model_id}"]
  }

  statement {
    sid       = "OwnLogGroup"
    actions   = ["logs:CreateLogGroup", "logs:DescribeLogStreams"]
    resources = [local.runtime_logs]
  }

  statement {
    sid       = "OwnLogStreams"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${local.runtime_logs}:log-stream:*"]
  }

  statement {
    sid       = "ListLogGroups"
    actions   = ["logs:DescribeLogGroups"]
    resources = ["arn:aws:logs:${var.region}:${local.account_id}:log-group:*"]
  }
}

resource "aws_iam_role" "runtime" {
  name               = "${local.prefix}-runtime"
  assume_role_policy = data.aws_iam_policy_document.runtime_trust.json
}

resource "aws_iam_role_policy" "runtime" {
  name   = "runtime"
  role   = aws_iam_role.runtime.id
  policy = data.aws_iam_policy_document.runtime.json
}

resource "aws_bedrockagentcore_agent_runtime" "agent" {
  agent_runtime_name = local.runtime_name
  role_arn           = aws_iam_role.runtime.arn

  agent_runtime_artifact {
    code_configuration {
      entry_point = ["app.py"]
      runtime     = "PYTHON_3_12"

      code {
        s3 {
          bucket = aws_s3_object.agent_code.bucket
          prefix = aws_s3_object.agent_code.key
        }
      }
    }
  }

  # Public network mode: no VPC, so no NAT gateway (CLAUDE.md rule 9). Calls still
  # need IAM-signed requests: no authorizer block means SigV4 (SDD 7.1).
  network_configuration {
    network_mode = "PUBLIC"
  }

  environment_variables = {
    GATEWAY_URL    = aws_bedrockagentcore_gateway.tools.gateway_url
    GATEWAY_REGION = var.region
    MODEL_ID       = var.model_id
  }

  depends_on = [aws_iam_role_policy.runtime]
}

# The runtime's log group is made on its first call with no expiry and no tags, and its
# name is only known once the runtime exists, so a resource cannot own it. Make it and
# set 7 days with the AWS CLI after the runtime is made.
# scripts/teardown.sh deletes the group once the runtime is gone.
resource "terraform_data" "runtime_logs" {
  input = {
    region = var.region
    name   = "/aws/bedrock-agentcore/runtimes/${aws_bedrockagentcore_agent_runtime.agent.agent_runtime_id}-DEFAULT"
  }
  triggers_replace = aws_bedrockagentcore_agent_runtime.agent.agent_runtime_id

  provisioner "local-exec" {
    # AgentCore makes the group on the first call, not when the runtime is created
    # (a fresh deploy failed here for that reason), so make it first if it is missing.
    # AgentCore then writes into the same group (tested: retention stayed 7 days).
    interpreter = ["bash", "-c"]
    environment = { MSYS_NO_PATHCONV = "1" } # Git Bash must not rewrite the leading "/"
    command     = <<-EOT
      aws logs create-log-group --region ${self.input.region} --log-group-name ${self.input.name} 2>/dev/null || true
      aws logs put-retention-policy --region ${self.input.region} --log-group-name ${self.input.name} --retention-in-days 7
    EOT
  }
}
