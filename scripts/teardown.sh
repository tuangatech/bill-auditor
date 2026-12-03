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

terraform destroy

echo "Resources still tagged Project=$project in $region (should be none):"
aws resourcegroupstaggingapi get-resources \
  --region "$region" \
  --tag-filters "Key=Project,Values=$project" \
  --query 'ResourceTagMappingList[].ResourceARN' \
  --output text
