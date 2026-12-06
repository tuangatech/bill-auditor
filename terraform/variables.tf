variable "project" {
  description = "Project name, used for tags and resource names."
  type        = string
  default     = "bill-auditor"
}

variable "environment" {
  description = "Environment name. There is only one (SDD 9.3)."
  type        = string
  default     = "dev"
}

variable "region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-east-1"
}

variable "owner" {
  description = "Value of the Owner tag."
  type        = string
}

variable "delete_after" {
  description = "Value of the DeleteAfter tag, YYYY-MM-DD."
  type        = string

  validation {
    condition     = can(regex("^\\d{4}-\\d{2}-\\d{2}$", var.delete_after))
    error_message = "delete_after must look like YYYY-MM-DD."
  }
}

variable "alert_email" {
  description = "Address that receives budget alerts. Set it in terraform.tfvars, never in a committed file."
  type        = string
  sensitive   = true
}

variable "budget_alert_thresholds_usd" {
  description = "Monthly account cost, in USD, at which an alert is sent."
  type        = list(number)
  default     = [10, 25, 50]

  validation {
    # AWS Budgets allows at most five notifications per budget.
    condition = (
      length(var.budget_alert_thresholds_usd) >= 1 &&
      length(var.budget_alert_thresholds_usd) <= 5 &&
      alltrue([for t in var.budget_alert_thresholds_usd : t > 0])
    )
    error_message = "Give 1 to 5 positive amounts."
  }
}

variable "data_retention_days" {
  description = "Days before uploads, extractions, findings and results expire."
  type        = number
  default     = 7
}

variable "model_id" {
  description = "Bedrock model ID of the LLM model (SDD 5.5). In-region only."
  type        = string
  default     = "zai.glm-4.7-flash"
}
