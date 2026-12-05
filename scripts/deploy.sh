#!/usr/bin/env bash
# Plan, show the plan, apply only after you type "yes".
# Packages the agent first (SDD 9.5); Lambda packaging is added with that code.
set -euo pipefail
cd "$(dirname "$0")/../terraform"

python ../scripts/build_agent.py

terraform init -input=false

# The saved plan holds variable values in plain text: remove it however we exit.
trap 'rm -f deploy.tfplan' EXIT
terraform plan -out=deploy.tfplan

read -r -p "Apply this plan? Type yes to continue: " answer
if [ "$answer" != "yes" ]; then
  echo "Not applied."
  exit 1
fi

terraform apply deploy.tfplan
