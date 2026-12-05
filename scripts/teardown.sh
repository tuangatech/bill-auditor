#!/usr/bin/env bash
# Destroy the stack (Terraform asks for confirmation), then list leftovers.
# Removal of resources made outside Terraform is added with them (SDD 9.5).
set -euo pipefail
cd "$(dirname "$0")/../terraform"

terraform init -input=false

# Ask Terraform which region and project it deploys (tfvars can override the
# defaults), so the leftover check cannot look in the wrong place. This reads
# variables, not state, so it also works if the state is lost.
region="$(echo 'var.region' | terraform console | tr -d '"\r')"
project="$(echo 'var.project' | terraform console | tr -d '"\r')"
runtime="$(echo 'local.runtime_name' | terraform console | tr -d '"\r')"
prefix="$(echo 'local.prefix' | terraform console | tr -d '"\r')"

terraform destroy

# AgentCore creates the runtime's log group itself, so Terraform does not remove it.
# Delete it now that the runtime is gone, so nothing can create it again.
export MSYS_NO_PATHCONV=1 # stop Git Bash rewriting names that start with "/"
list_log_groups() {
  aws logs describe-log-groups --region "$region" \
    --log-group-name-prefix "/aws/bedrock-agentcore/runtimes/${runtime}-" \
    --query 'logGroups[].logGroupName' --output text | tr -d '\r'
}
for group in $(list_log_groups); do
  aws logs delete-log-group --region "$region" --log-group-name "$group"
done
echo "Runtime log groups left (should be none):"
list_log_groups

echo "Resources still tagged Project=$project in $region (should be none):"
aws resourcegroupstaggingapi get-resources \
  --region "$region" \
  --tag-filters "Key=Project,Values=$project" \
  --query 'ResourceTagMappingList[].ResourceARN' \
  --output text

# The tag search above does not return IAM roles, so look for them by name.
echo "IAM roles named ${prefix}-* (should be none):"
aws iam list-roles \
  --query "Roles[?starts_with(RoleName, '${prefix}-')].RoleName" \
  --output text
