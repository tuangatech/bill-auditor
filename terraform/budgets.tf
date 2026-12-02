# Cost guard (spec section 7). The budget covers the whole account, not only
# this project, and only notifies: it never stops spending.

resource "aws_sns_topic" "budget_alerts" {
  name = "${local.prefix}-budget-alerts"
}

data "aws_iam_policy_document" "budget_alerts" {
  statement {
    sid       = "AllowBudgetsToPublish"
    actions   = ["SNS:Publish"]
    resources = [aws_sns_topic.budget_alerts.arn]

    principals {
      type        = "Service"
      identifiers = ["budgets.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
  }
}

resource "aws_sns_topic_policy" "budget_alerts" {
  arn    = aws_sns_topic.budget_alerts.arn
  policy = data.aws_iam_policy_document.budget_alerts.json
}

# AWS sends a confirmation link; no alerts arrive until it is clicked.
resource "aws_sns_topic_subscription" "budget_email" {
  topic_arn = aws_sns_topic.budget_alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_budgets_budget" "monthly_cost" {
  name         = "${local.prefix}-monthly-cost"
  budget_type  = "COST"
  limit_amount = tostring(max(var.budget_alert_thresholds_usd...))
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # Count usage before credits and refunds. With them included, an account with
  # free credits would show about $0 and no alert would ever fire.
  cost_types {
    include_credit = false
    include_refund = false
  }

  dynamic "notification" {
    for_each = var.budget_alert_thresholds_usd

    content {
      comparison_operator       = "GREATER_THAN"
      threshold                 = notification.value
      threshold_type            = "ABSOLUTE_VALUE"
      notification_type         = "ACTUAL"
      subscriber_sns_topic_arns = [aws_sns_topic.budget_alerts.arn]
    }
  }

  depends_on = [aws_sns_topic_policy.budget_alerts]
}
