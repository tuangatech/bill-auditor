# Bill-Auditor (medical bill auditor)

Personal learning project. An internal service for a fictional healthcare company: send it a hospital bill, the insurer's EOB and the visit documentation (three text-layer PDFs), and it returns structured findings (duplicates, bundled services, unsupported charges, balance mismatches) with evidence, confidence and dollar impact, plus an optional draft dispute letter. Not medical or legal advice.

Learning goals: Bedrock AgentCore, the Strands Agents SDK and MCP. Status: design and test data are written (trimmed on 2026-11-30, see the SDD section 16); no service code yet.

| Where | What |
| --- | --- |
| `docs/01.bill-auditor-spec.md` | Product spec |
| `docs/02.bill-auditor-solution-design.md` | Solution design (canonical) |
| `docs/03.dev-workflow.md` | How we build: the loop, definition of done, reviews |
| `docs/04.implementation-plan.md` | Day-by-day working checklist |
| `terraform/`, `scripts/` | Infrastructure and the deploy and teardown scripts |
| `data/` | Synthetic test set, `answer_key.json`, `scenarios.json` (see `data/README.txt`) |
| `tests/` | Offline tests. The data-integrity tests run today; rule and extraction tests are skipped until days 3 and 4 |
| `CLAUDE.md` | Rules for Claude Code in this repository |

## Run the checks

```
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

The checks above run offline and need no AWS account.

## Set up the AWS environment

Today the stack is the base layer (one S3 data bucket that is encrypted, private and expires data after 7 days, an SNS topic for email and a monthly cost budget with alerts at $10, $25 and $50) plus a "hello" agent on AgentCore Runtime that calls a "hello" Lambda tool through an AgentCore Gateway. Use a personal account with synthetic data only.

### 1. Prerequisites

- Terraform 1.9 or later, AWS CLI v2, Python 3.12 with `pip`, and a Bash shell (Git Bash works on Windows).
- AWS credentials for an IAM identity, not the root user, that can manage S3, SNS, Budgets, IAM roles, AgentCore and CloudWatch Logs. Turn on MFA. Set them up with `aws configure` and check them with `aws sts get-caller-identity`.

### 2. Local settings (once)

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Set `owner`, `delete_after` and `alert_email` in that file. The region defaults to `us-east-1`. The file is gitignored: never commit email addresses, account IDs, keys or Terraform state.

### 3. Deploy

```bash
./scripts/deploy.sh
```

It packages the agent into `build/agent.zip`, runs `terraform init` and `plan`, shows what will change and applies only if you type `yes`. A first deploy adds 22 resources and takes about 5 minutes, mostly creating the runtime.

Then click the confirmation link that AWS emails to `alert_email`. No alert arrives until you do, and each new deploy after a teardown sends a new link.

### 4. Tear down

```bash
./scripts/teardown.sh
```

It runs `terraform destroy` (type `yes` to confirm), deletes the agent's log group (the deploy creates it outside Terraform's state, so destroy leaves it), then prints three leftover checks: runtime log groups, resources tagged `Project=bill-auditor` and IAM roles named `bill-auditor-dev-*`. All three should be empty. It deletes the bucket with everything in it, and the budget alerts go away too.

### Things to know

- In Git Bash, include the `./` (or run `bash scripts/deploy.sh`); a bare `deploy.sh` gives "command not found".
- The budget watches the whole account's monthly cost before credits. It only sends email, and billing data can lag by hours. It does not stop spending.
- Terraform state is a local file in `terraform/`. Keep it until you have torn down; without it, resources have to be removed by hand.
