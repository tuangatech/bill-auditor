"""Tools Lambda, called by AgentCore Gateway. Day 2 spike: one hello tool.

The Gateway passes the tool's arguments as the event and its name, prefixed with the
target name, in the client context.
"""

import time
from typing import Any

MAX_DELAY_SECONDS = 55  # under the 60 second Lambda timeout (terraform/lambda.tf)


def hello(arguments: dict[str, Any]) -> dict[str, Any]:
    """Answer, after waiting or failing if asked: the spike tests the timeout and errors."""
    delay = arguments.get("delay_seconds", 0)
    if type(delay) is not int or not 0 <= delay <= MAX_DELAY_SECONDS:
        raise ValueError(f"delay_seconds must be an integer from 0 to {MAX_DELAY_SECONDS}")
    fail = arguments.get("fail", False)
    if type(fail) is not bool:
        raise ValueError("fail must be true or false")
    if fail:
        raise RuntimeError("hello failed because it was asked to")
    if delay:
        time.sleep(delay)
    return {"tool": "hello", "waited_seconds": delay}


TOOLS = {"hello": hello}


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Lambda entry point."""
    full_name = context.client_context.custom["bedrockAgentCoreToolName"]
    name = full_name.split("___", 1)[-1]
    if name not in TOOLS:
        raise ValueError("unknown tool")
    print(f"tool={name}")  # names only: arguments and results are never logged
    return TOOLS[name](event)
