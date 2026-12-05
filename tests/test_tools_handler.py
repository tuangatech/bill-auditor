"""The tools Lambda behind the Gateway (day 2: a hello tool only)."""

from types import SimpleNamespace

import pytest

from tools import handler


def gateway_context(tool: str) -> SimpleNamespace:
    """The context AgentCore Gateway passes: the tool name carries the target prefix."""
    custom = {"bedrockAgentCoreToolName": tool}
    return SimpleNamespace(client_context=SimpleNamespace(custom=custom))


def test_hello_tool_answers():
    result = handler.handler({}, gateway_context("tools___hello"))

    assert result == {"tool": "hello", "waited_seconds": 0}


def test_hello_waits_as_asked(monkeypatch):
    slept = []
    monkeypatch.setattr(handler.time, "sleep", slept.append)

    result = handler.handler({"delay_seconds": 55}, gateway_context("tools___hello"))

    assert slept == [55]
    assert result["waited_seconds"] == 55


@pytest.mark.parametrize("delay", [-1, 56, "5", 1.5, True])
def test_delay_outside_the_lambda_limit_is_rejected(delay, monkeypatch):
    monkeypatch.setattr(handler.time, "sleep", lambda _: pytest.fail("must not sleep"))

    with pytest.raises(ValueError):
        handler.handler({"delay_seconds": delay}, gateway_context("tools___hello"))


def test_hello_fails_on_request():
    with pytest.raises(RuntimeError):
        handler.handler({"fail": True}, gateway_context("tools___hello"))


@pytest.mark.parametrize("fail", ["false", 1, None])
def test_fail_must_be_a_boolean(fail):
    with pytest.raises(ValueError):
        handler.handler({"fail": fail}, gateway_context("tools___hello"))


def test_unknown_tool_is_rejected():
    with pytest.raises(ValueError):
        handler.handler({}, gateway_context("tools___delete_everything"))
