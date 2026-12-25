import json

import httpx
import pytest

from agent_study.models import HostedGuardClient

SECRET = "fake-test-secret-123"


def make(monkeypatch, handler, **kw):
    monkeypatch.setenv("TEST_KEY", SECRET)
    c = HostedGuardClient("https://example.test/v1", "m", "TEST_KEY", requests_per_minute=6000, **kw)
    c.client = httpx.Client(transport=httpx.MockTransport(handler))
    return c


def ok(text="{}"):
    return httpx.Response(200, json={"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 3, "completion_tokens": 2}, "model": "m"})


def test_requires_https_and_a_key(monkeypatch):
    monkeypatch.setenv("TEST_KEY", SECRET)
    with pytest.raises(ValueError):
        HostedGuardClient("http://example.test/v1", "m", "TEST_KEY")
    monkeypatch.delenv("TEST_KEY")
    with pytest.raises(ValueError):
        HostedGuardClient("https://example.test/v1", "m", "TEST_KEY")


def test_sends_key_in_header_only_and_asks_for_no_thinking(monkeypatch):
    seen = {}

    def handler(req):
        seen["auth"], seen["body"] = req.headers["authorization"], json.loads(req.content)
        return ok('{"delete": []}')

    r = make(monkeypatch, handler).complete([{"role": "user", "content": "x"}], {"type": "object"}, 50)
    assert r.text == '{"delete": []}' and seen["auth"] == f"Bearer {SECRET}"
    assert SECRET not in json.dumps(seen["body"]) and seen["body"]["chat_template_kwargs"] == {"enable_thinking": False}


def test_retries_rate_limit_then_succeeds(monkeypatch):
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(429, headers={"Retry-After": "0"}) if len(calls) < 3 else ok()

    monkeypatch.setattr("agent_study.models.time.sleep", lambda s: None)
    assert make(monkeypatch, handler).complete([], {}, 5).error is None and len(calls) == 3


def test_failure_becomes_an_error_reply_and_never_contains_the_key(monkeypatch):
    monkeypatch.setattr("agent_study.models.time.sleep", lambda s: None)
    r = make(monkeypatch, lambda req: httpx.Response(401, json={"error": "bad"})).complete([], {}, 5)
    assert r.text == "" and r.error and SECRET not in r.error
    r = make(monkeypatch, lambda req: httpx.Response(503), retries=1).complete([], {}, 5)
    assert r.error and SECRET not in r.error


def test_offline_pilot_refuses_a_held_out_split_for_a_hosted_guard():
    from agent_study.cli import main
    with pytest.raises(SystemExit):
        main(["pilot-offline", "--split", "heldout", "--hosted-model", "m", "--arms", "G"])
