output "data_bucket_name" {
  description = "Bucket for uploads, extractions, findings and results."
  value       = aws_s3_bucket.data.bucket
}

output "budget_alert_topic_arn" {
  description = "SNS topic that receives budget alerts."
  value       = aws_sns_topic.budget_alerts.arn
}

output "agent_runtime_arn" {
  description = "AgentCore Runtime to invoke."
  value       = aws_bedrockagentcore_agent_runtime.agent.agent_runtime_arn
}
