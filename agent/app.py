"""Day 2 spike: a hello agent that can call the hello tool through the Gateway.

No audit logic. The request picks a mode and, for a tool call, a delay or a failure.
The prompt and the tool name are fixed here.
"""

import os
import platform
import uuid
from typing import Any

import boto3
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from gateway_client import mcp_client

HELLO_TOOL = "tools___hello"  # <target name>___<tool name>
PROMPT = "Call the hello tool once with no arguments, then say which tool answered."

app = BedrockAgentCoreApp()


def call_tool(client: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    """Call the hello tool directly, as the orchestrator will: no model involved."""
    result = client.call_tool_sync(str(uuid.uuid4()), HELLO_TOOL, arguments)
    return {"status": result["status"], "content": [c.get("text") for c in result["content"]]}


def ask_agent(client: Any, model_id: str, region: str) -> dict[str, Any]:
    """Let a Strands agent with the LLM model call the tool over MCP."""
    from strands import Agent
    from strands.models import BedrockModel

    model = BedrockModel(
        model_id=model_id, region_name=region, temperature=0, max_tokens=300, streaming=False
    )
    # Only the hello tool, however many the Gateway lists.
    tools = [tool for tool in client.list_tools_sync() if tool.tool_name == HELLO_TOOL]
    # callback_handler=None: Strands prints replies by default, which would log them.
    agent = Agent(model=model, tools=tools, callback_handler=None)
    result = agent(PROMPT, limits={"turns": 3})  # max_tokens caps one reply, not the loop
    usage = result.metrics.accumulated_usage
    return {
        "reply": str(result).strip(),
        "tools_called": sorted(result.metrics.tool_metrics),
        "tokens": usage["totalTokens"],
    }


@app.entrypoint
def invoke(payload: dict[str, Any]) -> dict[str, Any]:
    """mode "tool" or "agent" uses the Gateway; anything else reports where this runs."""
    mode = payload.get("mode") if isinstance(payload, dict) else None
    if mode not in ("tool", "agent"):
        return {"status": "ok", "python": platform.python_version(), "machine": platform.machine()}

    region = os.environ["GATEWAY_REGION"]
    credentials = boto3.Session().get_credentials()
    with mcp_client(os.environ["GATEWAY_URL"], region, credentials) as client:
        if mode == "agent":
            return ask_agent(client, os.environ["MODEL_ID"], region)
        arguments = {k: payload[k] for k in ("delay_seconds", "fail") if k in payload}
        return call_tool(client, arguments)


if __name__ == "__main__":
    app.run()
