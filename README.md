# Bill-Auditor (medical bill auditor)

Personal learning project. An internal service for a fictional healthcare company: send it a hospital bill, the insurer's EOB and the visit documentation (three text-layer PDFs), and it returns structured findings (duplicates, bundled services, unsupported charges, balance mismatches) with evidence, confidence and dollar impact, plus an optional draft dispute letter. Not medical or legal advice.

Learning goals: Bedrock AgentCore, the Strands Agents SDK and MCP. Status: design and test data are written (trimmed on 2026-11-30, see the SDD section 16); no service code yet.

| Where | What |
| --- | --- |
| `docs/01.bill-auditor-spec.md` | Product spec |
| `docs/02.bill-auditor-solution-design.md` | Solution design (canonical) |
| `docs/03.dev-workflow.md` | How we build: the loop, definition of done, reviews |
| `data/` | Synthetic test set, `answer_key.json`, `scenarios.json` (see `data/README.txt`) |
| `tests/` | Offline tests. The data-integrity tests run today; rule and extraction tests are skipped until days 3 and 4 |
| `CLAUDE.md` | Rules for Claude Code in this repository |

## Run the checks

```
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

The checks above run offline. AWS is first needed on day 1 (Terraform for S3, Cognito and budget alerts), and only after you approve the spend.
