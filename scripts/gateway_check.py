"""Day 2 spike: call the deployed Gateway from this machine.

    python scripts/gateway_check.py <gateway url> [--region us-east-1] [--model MODEL_ID]

Signs with your local AWS credentials. Checks that an unsigned request is refused,
then lists the tools, calls hello normally, slowly (55 s) and failing. With --model,
a Strands agent also calls the tool (a small model cost).
Exits non-zero if a check fails.
Needs the libraries in agent/requirements.in.
"""

import argparse
import sys
import time
from pathlib import Path

import boto3
import httpx2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
from app import HELLO_TOOL, ask_agent, call_tool  # noqa: E402
from gateway_client import mcp_client  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--region", default="us-east-1")
    parser.add_argument("--model")
    args = parser.parse_args()

    list_request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    accept = {"Accept": "application/json, text/event-stream"}
    unsigned = httpx2.post(args.url, json=list_request, headers=accept, timeout=30)
    print(f"unsigned tools/list: HTTP {unsigned.status_code} {unsigned.text[:200]}")
    if unsigned.status_code not in (401, 403):
        sys.exit("FAILED: the Gateway did not refuse an unsigned request")

    failures = []
    credentials = boto3.Session().get_credentials()
    with mcp_client(args.url, args.region, credentials) as client:
        names = [tool.tool_name for tool in client.list_tools_sync()]
        print("tools:", names)
        if HELLO_TOOL not in names:
            failures.append(f"{HELLO_TOOL} is not listed")
        calls = (({}, "success"), ({"delay_seconds": 55}, "success"), ({"fail": True}, "error"))
        for arguments, expected in calls:
            start = time.monotonic()
            result = call_tool(client, arguments)
            print(f"{arguments}: {result} in {time.monotonic() - start:.1f} s")
            if result["status"] != expected:
                failures.append(f"{arguments}: status {result['status']}, expected {expected}")
        if args.model:
            reply = ask_agent(client, args.model, args.region)
            print("agent:", reply)
            if HELLO_TOOL not in reply["tools_called"]:
                failures.append("the agent did not call the tool")
    if failures:
        sys.exit("FAILED: " + "; ".join(failures))
    print("all checks passed")


if __name__ == "__main__":
    main()
