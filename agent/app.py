"""Day 2 spike: the smallest agent AgentCore Runtime can host. No model, no tools yet."""

import platform
from typing import Any

from bedrock_agentcore.runtime import BedrockAgentCoreApp

app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload: dict[str, Any]) -> dict[str, str]:
    """Answer any request, reporting where the code is running."""
    return {
        "status": "ok",
        "python": platform.python_version(),
        "machine": platform.machine(),
    }


if __name__ == "__main__":
    app.run()
