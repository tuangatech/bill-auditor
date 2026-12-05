"""MCP client for the AgentCore Gateway, with requests signed by IAM (SigV4)."""

from collections.abc import Generator
from typing import Any

import httpx2
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

SERVICE = "bedrock-agentcore"


class SigV4(httpx2.Auth):
    """Sign each HTTP request with AWS credentials, using botocore's signer."""

    requires_request_body = True  # the signature covers the body

    def __init__(self, credentials: Any, region: str) -> None:
        self.credentials = credentials
        self.region = region

    def auth_flow(
        self, request: httpx2.Request
    ) -> Generator[httpx2.Request, httpx2.Response, None]:
        # Only the URL and body are signed (botocore adds the host), so headers the
        # HTTP library changes on the way out cannot break the signature.
        signed = AWSRequest(method=request.method, url=str(request.url), data=request.content)
        # Frozen per request, so refreshed role credentials are picked up.
        SigV4Auth(self.credentials.get_frozen_credentials(), SERVICE, self.region).add_auth(signed)
        request.headers.update(dict(signed.headers.items()))
        yield request


def mcp_client(url: str, region: str, credentials: Any) -> Any:
    """A Strands MCPClient for the Gateway. Use it as a context manager.

    Without credentials the requests are unsigned, which the Gateway must refuse.
    """
    from strands.tools.mcp import MCPClient  # imported here so signing tests need no Strands

    return MCPClient(url=url, auth_provider=SigV4(credentials, region) if credentials else None)
