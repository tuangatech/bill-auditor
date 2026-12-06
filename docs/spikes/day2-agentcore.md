# Day 2 spike: AgentCore

Notes from the spike. Answers marked **tested** were observed in our account (`us-east-1`); **docs** means read in AWS or Anthropic documentation and not yet proven by us. Checked 2026-12-02 to 2026-12-05. To be folded into design section 15 when the spike ends.

The LLM model was chosen on 2026-12-03 (design 5.5). Model names appear below because they record what was tested.

## Findings so far

| Question | Answer | How known |
| --- | --- | --- |
| Do the AgentCore control APIs answer in `us-east-1`? | Yes: listing agent runtimes and gateways works (none exist yet) | tested |
| Can the account call Claude Haiku 5.5? | **No.** `Converse` on `us.anthropic.claude-haiku-5-5` returns `AccessDeniedException`, "not available for this account". Model availability shows authorization and entitlement fine, agreement `NOT_AVAILABLE`; one agreement offer is listed. Nothing was accepted | tested |
| Would the `global.` profile or an IAM change fix it? (2026-12-03) | No. `global.anthropic.claude-haiku-5-5` is refused with the same error. IAM simulation allows the Bedrock and Marketplace actions, there is no permissions boundary or organization, and the same identity calls Haiku 4.5 | tested |
| How is access granted, then? | AWS docs: some models need extra account-level access that a Marketplace subscription does not grant; if it is still refused, contact AWS Sales. Commercial regions no longer have a model access request page | docs |
| Can it call Claude Haiku 4.5? | Yes, through `us.anthropic.claude-haiku-4-5-20251001-v1:0`, with `temperature` 0 accepted | tested |
| Can it call GLM 4.7 Flash (`zai.glm-4.7-flash`)? (2026-12-03) | Yes through `Converse` in `us-east-1`: a plain reply and a tool call both worked, with `temperature` 0. | tested |
| Does the LLM model take a forced tool choice? (2026-12-03) | Yes: `any` and a named tool, 3 of 3 runs each, with correct values and quotes | tested |
| Native structured output (`outputConfig`, JSON schema)? | Yes, 3 of 3 correct, using about a third of the tokens of the forced-tool calls | tested |
| Strands agent with a tool and `structured_output_model`? | Yes, 3 of 3 correct (strands-agents 1.69.0); two or three model cycles, about 1,100 to 1,800 tokens. The tool was a local function, not MCP | tested |
| Any oddity? | Strands warned twice that a reply said `end_turn` while holding a tool call, and corrected it. Our own `Converse` code should look for tool-use blocks, not only the stop reason | tested |
| GLM 4.7 Flash price and limits | $0.07 in and $0.40 out per million tokens (US East, Standard); 203K context; structured outputs listed; in-region only, no inference profiles; end of life 2027-03-30 (model card says Legacy, the API says `ACTIVE`) | docs |
| Does Haiku 5.5 accept `temperature`? | No: non-default `temperature`, `top_p` and `top_k` are rejected. Design section 4 asks for low temperature, so it must change if 5.5 is used | docs (not testable without access) |
| Direct code deployment (zip) | Available; package limit 250 MB. Python version and arm64 packaging confirmed in the next two rows | docs |
| Can the zip be built on Windows without Docker? | Yes: `pip` fetches Linux arm64 wheels (`scripts/build_agent.py`); 22 MB; both native libraries are arm64; the same inputs give the same bytes. `PYTHON_3_12` is an accepted runtime and Terraform has a `code_configuration` block. | tested |
| Zip upload or arm64 container? | **Zip.** The runtime reached `READY` and answered, reporting Python 3.12.15 on `aarch64`. No Docker or ECR needed. Creating it took about 4 minutes; later calls in the same session took 0.1 s, the first 2.1 s | tested |
| Does the runtime role need to read the code zip from S3? | No: it has no S3 permission and the deploy worked. Logging permissions on its own log group were enough to run and write logs | tested |
| Terraform for the runtime | `aws_bedrockagentcore_agent_runtime` with `code_configuration` (provider 6.74.0). No endpoint resource needed for the `DEFAULT` endpoint, and no authorizer block gives IAM auth | tested |
| Who creates the runtime's log group, and when? (corrected 2026-12-05) | AgentCore does, with no expiry, **on the runtime's first call, not when the runtime is created**. An earlier run saw it 1 s after creation, so the first version of the retention step failed on a fresh deploy: the runtime was `READY` for minutes with no group, and the first call created it within 5 s. Fix: the step now creates the group if it is missing and then sets 7 days. Tested: with the group created first, the runtime wrote 2 log streams into it and the retention stayed 7 days. `scripts/teardown.sh` deletes the group | tested |
| Does teardown and a fresh deploy work with the runtime? (2026-12-05) | Yes: 14 resources destroyed with no log group, tagged resource or role left, then 14 created and a second plan showed no changes. Deleting the runtime took about 3 minutes, creating it about 4. On the new runtime a signed call gave 200, an unsigned call 403, and log retention was 7 days | tested |
| Does the tag search find IAM roles? | No: the deployed, tagged runtime role was not listed by `resourcegroupstaggingapi get-resources`, so teardown also looks for roles by name | tested |
| Signed and unsigned call to the runtime | Signed: HTTP 200. Unsigned: HTTP 403, `Missing Authentication Token` | tested |
| Session lifetime defaults | Idle timeout 900 s, maximum 28,800 s. Memory is billed while a session lives | tested (values), docs (billing) |
| Any oddity? | One `Invalid HTTP request received` warning in the runtime log; cause unknown, both calls succeeded | tested |
| Gateway invocation timeout | 15 minutes, adjustable; the 60 second Lambda fits | docs |
| Runtime synchronous request | 15 minutes, 100 MB payload | docs |
| Gateway tool payload | 6 MB | docs |
| Runtime and Gateway prices | Match spec section 7: $0.1276 per vCPU-hour and $0.0169 per GB-hour (arm), $0.005 per 1,000 Gateway calls | docs |
| Evaluations prices | The pricing page showed figures that differ from spec section 7; check before using Evaluations | docs |
| Bedrock price of Haiku 5.5 and 4.5 | Not verified. Anthropic list prices per million tokens: 5.5 $0.10 in and $0.50 out (prompts up to 100K), 4.5 $1 and $5 | docs |
| Can the Strands MCP client call a Gateway with `AWS_IAM` auth? (2026-12-05) | **Yes**, with our own `httpx2.Auth` class over `botocore` SigV4 (`agent/gateway_client.py`), from the laptop and from the runtime. `mcp` 2.3.0 uses `httpx2`, not `httpx` | tested |
| Why not `mcp-proxy-for-aws`? | It resolves to 80 packages against 50 without it (FastMCP among them), for signing alone. Its use was not tried | tested (resolution) |
| Unsigned and unauthorized Gateway calls | Unsigned: HTTP 401, `Authentication error - Invalid credentials`. Signed with credentials lacking permission: HTTP 403, `Insufficient permissions` | tested |
| Signed runtime call without permission | HTTP 403, `AccessDeniedException` | tested |
| What does a client see? | One tool, `tools___hello` (`<target>___<tool>`). The Lambda gets the arguments as the event and that name in `context.client_context.custom["bedrockAgentCoreToolName"]` | tested |
| Does a slow tool call fit? | Yes: 55 s through the Gateway, from the laptop and from the runtime | tested |
| What happens when the tool raises? | The caller gets status `error` with only "An internal error occurred. Please retry later." Lambda logs the exception message and traceback | tested |
| Strands agent with the LLM model and an MCP tool, in the runtime | Yes: called `tools___hello`, 531 tokens, about 7 s. Needs only `bedrock:InvokeModel` on the model (streaming off) | tested |
| Terraform for the Gateway | `aws_bedrockagentcore_gateway` (`protocol_type` MCP, `authorizer_type` AWS_IAM) and `aws_bedrockagentcore_gateway_target` (`gateway_iam_role`, `mcp.lambda`, inline tool schema). 8 new resources, second plan clean. No Lambda resource policy needed in the same account | tested |
| Package size with Strands | 31.7 MB (limit 250 MB); updating the runtime took about 4 minutes, and the upload from the laptop about as long | tested |
| Teardown and a fresh deploy with the Gateway and Lambda (2026-12-05) | Yes, twice: 22 resources destroyed with no log group, tagged resource or IAM role left, then 22 created; the second deploy ran after the retention fix and had no errors. Then the Gateway check passed, the runtime answered status, tool, failing-tool and agent calls (agent: 531 tokens, 5.7 s), an unsigned runtime call gave 403, both log groups had 7 days and a second plan showed no changes. Deleting the runtime took about 3.5 minutes, creating it about 4 | tested |
| Does the tag search find the new resources? | Yes, with the stack up: runtime, its endpoint, Gateway, Lambda and its log group, bucket, topic and budget. Not IAM roles or the runtime's own log group, which teardown checks by name | tested |
| Client read timeout (2026-12-05) | A 55 s tool call through the runtime took 117 s with boto3's defaults: the client gave up at 60 s and sent the request again, so the tool ran twice. Callers need a longer `read_timeout` and `max_attempts=1` | tested |
| Fresh-context review of the spec and design (2026-12-05) | A subagent without this session's context said the design holds. Its points are in `docs/04.implementation-plan.md`; three corrections went into the spec and design | tested |
| What is in the logs? | Runtime: completion lines and the `Invalid HTTP request received` warning, now seen once per call. Lambda: tool names and request reports. No model reply or tool result | tested |

## Still open

- Evaluations prices (above), before Evaluations is used.

## Sources

- [Claude Haiku 5.5 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html)
- [Claude in Amazon Bedrock: access](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock)
- [AgentCore direct code deployment](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-code-deploy.html)
- [AgentCore quotas](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html)
- [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/)
- [Amazon Bedrock model access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html)
- [GLM 4.7 Flash model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-zai-glm-4-7-flash.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
