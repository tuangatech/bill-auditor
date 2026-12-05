"""SigV4 signing for MCP calls to the Gateway. No AWS needed: the keys are fake."""

import httpx2
from botocore.credentials import Credentials

from agent.gateway_client import SigV4

URL = "https://example.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp"
KEYS = Credentials("AKIDEXAMPLE", "not-a-real-key", "session-token")


def sign(body: bytes) -> httpx2.Request:
    request = httpx2.Request("POST", URL, content=body, headers={"Accept": "application/json"})
    return next(SigV4(KEYS, "us-east-1").auth_flow(request))


def test_request_is_signed_for_the_agentcore_service():
    headers = sign(b"{}").headers

    assert headers["Authorization"].startswith("AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/")
    assert "/us-east-1/bedrock-agentcore/aws4_request" in headers["Authorization"]
    assert headers["X-Amz-Security-Token"] == "session-token"
    assert headers["X-Amz-Date"]
    assert headers["Accept"] == "application/json"  # the caller's headers are kept


def test_signature_covers_the_body():
    first = sign(b'{"id": 1}').headers["Authorization"]
    second = sign(b'{"id": 2}').headers["Authorization"]

    assert first.rsplit("Signature=", 1)[1] != second.rsplit("Signature=", 1)[1]


def test_body_is_read_before_signing():
    assert SigV4.requires_request_body
