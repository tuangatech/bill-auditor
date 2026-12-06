# TODO: what we need to start Bill-Auditor

Rewritten 2026-11-30 after the scope trim. Read this first, then `CLAUDE.md` and `docs/03.dev-workflow.md`.

## Where things stand

- Docs: spec v0.7, SDD Draft 0.12 (section 16 lists every cut and why), dev workflow Draft 0.3. The scope trim is not reviewed by you yet (see "Decisions"). A consistency review on 2026-12-01 fixed the conflicts it found; the order of request checks is now in SDD 7.3.
- Data: trimmed synthetic set (cases A, B, I1, N1 to N3, 8 scenarios). Do not edit `data/` or the key unless asked (CLAUDE.md rule 2). The trim itself was a ground-truth change you asked for; the earlier set is in `..\claim-audit-backup-2026-11-30`.
- Code: a hello agent (`agent/`), a hello tool Lambda (`tools/`) and their Terraform; no audit logic yet. `tests/` has data-integrity tests plus skipped placeholders for day 3 (extraction) and day 4 (rules).
- Offline suite: `45 passed, 14 skipped`; `ruff` is clean.
- Git repository on `main`, remote `github.com/tuangatech/bill-auditor` (public). Day 1 is merged: Terraform for the data bucket and budget alerts, deployed. Branch protection is on: the ruleset `protect-main` requires a pull request and the `python` and `terraform` checks, and blocks force pushes and deletion.
- Tools found on this machine (2026-11-16): Python 3.12.10, AWS CLI 2.36, Terraform 1.16, Git 2.55, Docker 29.6.
- AWS CLI has credentials and default region `us-east-1`. AgentCore answers there; the LLM model works (SDD 5.5; `docs/spikes/day2-agentcore.md`).

## 1. Decisions to make before day 1

- [ ] Read SDD section 16 (what was cut) and confirm it. Two things differ from the trim list I first proposed: the CI ground-truth guard stays (it is ten lines and protects the key), and the quote check on note facts stays in a reduced form (SDD 5.3).
- [x] Project name: `bill-auditor` (renamed from `claim-audit` on 2026-11-30; folder, docs filenames and text updated).
- [ ] The rule for disputed lines the EOB did not deny (patient share only, SDD 6.3). The answer key never exercises it; a unit test must.
- [ ] Review items still open: a local seam so the orchestrator can be tested offline, running model scenarios about 3 times to measure flakiness.

## 2. After the restart (10 minutes)

- [ ] Open the folder in VS Code and start Claude Code.
- [ ] `python -m pip install -r requirements-dev.txt`
- [ ] `python -m pytest` shows 45 passed, 14 skipped. `python -m ruff check .` is clean.
- [ ] `python --version` is 3.12.x, `terraform --version`, `aws --version`, `git --version` all still work.
- [ ] `rtk gain` works (global RTK hook), otherwise ignore.

## 3. Repository setup

- [x] `git init`; `.gitignore` covers `.terraform/`, `*.tfstate*`, `.venv`, `__pycache__`, `.env` and key files.
- [x] First commit (docs, data, tests, config). Commit messages and PR text: no "co-authored" or "by Claude" lines.
- [x] GitHub repo created and pushed (made public on 2026-12-01; synthetic data only).
- [x] Labels: `ground-truth-change` created; `bug`, `enhancement` and `documentation` are GitHub's defaults and are the ones we use.
- [x] Branch protection on `main` (ruleset `protect-main`: PR required with 0 approvals, `python` and `terraform` checks required, no force push or deletion, bypass list empty). Merge by squash.
- [x] `.github/workflows/ci.yml` ran green on PR #1. Still to see: terraform fmt/validate once `.tf` exists, and the guard failing on an unlabeled change to the key.

## 4. AWS account hygiene (day 1, needs your approval before any spend)

- [x] Confirm which AWS account the CLI points to: a personal account, IAM user (do not paste the account ID into the repo or docs).
- [ ] Prefer a dedicated account or at least a non-root IAM user/role with MFA. Check that MFA is on.
- [x] Budgets and email alerts at $10, $25 and $50.
- [x] Region: `us-east-1`. AgentCore answers there.
- [x] Model access: the LLM model answers in `us-east-1` with no access request (SDD 5.5).
- [ ] Pricing: AgentCore Runtime, Gateway and the LLM model checked. Evaluations still to verify.
- [ ] Remember: no NAT gateway, no always-on database or load balancer, 7-day log retention (CLAUDE.md rule 9).

## 5. Day 1: foundation (branch `day-1/foundation`)

Follow the loop: branch, plan, tests first, small chunks, review, docs, PR.

- [x] Flat Terraform in `terraform/` (SDD 9.4): `s3.tf` (data bucket, SSE-S3, lifecycle rules) and `budgets.tf` (Budgets, SNS). Local state. No Cognito (cut on 2026-12-02, SDD section 16).
- [x] All resources tagged `Project`, `Owner`, `DeleteAfter`; names prefixed `bill-auditor-dev-`.
- [x] `terraform fmt -check` and `terraform validate` pass; `terraform plan` reviewed before any apply.
- [x] `/security-review` on IAM. Day 1 created no IAM roles (checked by hand); run on day 2 for the runtime, Gateway and Lambda roles, no findings.
- [x] Done when `deploy` and `destroy` both work. Both were run on day 1.

## 6. Day 2: AgentCore spike (the design depends on its answers)

Write the plan first. Record results in `docs/spikes/day2-agentcore.md`, fold them into SDD section 15, then run the one fresh-context review of the spec and design.

Answer these (SDD open questions 1 to 6):

- [x] Region that has AgentCore and the LLM model together? `us-east-1`.
- [x] Direct code deployment (Python zip) works; no arm64 container needed.
- [x] Can the orchestrator and the Strands MCP client send SigV4-signed requests to a Gateway with `AWS_IAM` auth?
- [x] An unsigned call to the deployed runtime returns 403 (T1).
- [x] Exact Terraform arguments: runtime and Gateway are plain Terraform; no `scripts/agentcore_extras.py` needed.
- [x] Gateway timeout vs the Lambda 60 s limit: 15 minutes by the AWS quotas page; a 55 s call returned.
- [x] The one fresh-context review of the spec and design is done. Its follow-ups, to decide before days 3 to 7, are in `docs/04.implementation-plan.md`.
- [x] Teardown and a fresh deploy work with the Gateway and Lambda (22 resources).

Fallbacks are in the SDD (section 15).

## 7. Days 3 to 7 (summary only; full plan in spec section 8)

3 extraction tool with text-layer table rebuild. 4 deterministic rules in Lambda (tests first from the answer key). 5 orchestrator with fake model client, then the Strands note-reading step and `check_documentation`. 6 deploy Runtime and Gateway, `draft_letter`, the mock client calls it. 7 evaluation run, write-up, cost report, teardown.

Cut order if time runs short: AgentCore Evaluations, then the multi-agent exercise.

## Rules to keep in mind

- Synthetic data only. No employer code, data or designs.
- Never edit `data/answer_key.json`, `data/scenarios.json` or the files in `data/` unless asked; those changes go in their own PR with the `ground-truth-change` label.
- Never send `answer_key.json` to the service.
- Code does the math and the rules; money uses `Decimal`; the model has exactly two steps.
- Ask before pushing, opening PRs, enabling workflows or spending AWS money.
