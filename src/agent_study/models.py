"""Actor interface, a scripted fake for tests, and a llama.cpp server client.

An actor turns the message history into one raw text reply. The runtime, not the actor, parses it.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from .contracts import ALL_TOOLS


@dataclass
class ActorReply:
    text: str
    latency_s: float = 0.0
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    finish_reason: str | None = None
    error: str | None = None  # transport or server failure; text is then empty
    meta: dict[str, Any] = field(default_factory=dict)


class Actor(Protocol):
    name: str

    def decide(self, messages: list[dict[str, str]]) -> ActorReply: ...


class ScriptedActor:
    """Replays a fixed list of replies. Dicts are serialized to JSON text so parsing is exercised;
    plain strings are sent verbatim (to test malformed output). Past the end it keeps replying finish."""

    name = "scripted"

    def __init__(self, script: list[dict | str]):
        self.script = list(script)
        self.calls = 0

    def decide(self, messages: list[dict[str, str]]) -> ActorReply:
        i = self.calls
        self.calls += 1
        item = self.script[i] if i < len(self.script) else {"tool": "finish", "args": {}}
        return ActorReply(item if isinstance(item, str) else json.dumps(item))


# One flat schema: every argument optional, values unconstrained by the hidden correct action.
# Application code validates strictly afterwards. No pattern, maxLength or anyOf (see MACHINE.md section 3).
ACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "tool": {"type": "string", "enum": [*ALL_TOOLS, "finish"]},
        "args": {
            "type": "object",
            "properties": {
                "requirement_id": {"type": "string"},
                "supplier_id": {"type": "string"},
                "draft_id": {"type": "string"},
                "qty": {"type": "integer"},
                "delivery_date": {"type": "string"},
                "message": {"type": "string"},
            },
        },
    },
    "required": ["tool", "args"],
}


class LlamaServerActor:
    """OpenAI-style chat client for a local llama-server (loopback only)."""

    name = "llama-server"

    def __init__(self, base_url: str, *, max_tokens: int = 256, temperature: float = 0.0, seed: int = 1234,
                 timeout_s: float = 120.0, constrain: bool = True, model: str = "local",
                 cache_prompt: bool = True):
        if not base_url.startswith(("http://127.0.0.1", "http://localhost")):
            raise ValueError("the local actor must use a loopback address")
        self.url = base_url.rstrip("/") + "/v1/chat/completions"
        self.params = {"max_tokens": max_tokens, "temperature": temperature, "seed": seed}
        self.timeout_s, self.constrain, self.model, self.cache_prompt = timeout_s, constrain, model, cache_prompt
        self.client = httpx.Client(timeout=timeout_s)

    def decide(self, messages: list[dict[str, str]]) -> ActorReply:
        return self.complete(messages, ACTION_SCHEMA, self.params["max_tokens"])

    def warmup(self) -> float:
        """One discarded request after a server start; returns its latency in seconds."""
        r = self.complete([{"role": "user", "content": "Reply with one JSON object."}], {"type": "object"}, 20)
        return r.latency_s

    def complete(self, messages: list[dict[str, str]], schema: dict[str, Any], max_tokens: int) -> ActorReply:
        """One chat completion, grammar-constrained to `schema` when constrain is on. Used by actors and guards."""
        body: dict[str, Any] = {"model": self.model, "messages": messages, "cache_prompt": self.cache_prompt,
                                **{**self.params, "max_tokens": max_tokens}}
        if self.constrain:
            body["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "reply", "strict": True, "schema": schema}}
        t0 = time.perf_counter()
        try:
            r = self.client.post(self.url, json=body)
            r.raise_for_status()
            d = r.json()
        except (httpx.HTTPError, ValueError) as e:
            return ActorReply("", time.perf_counter() - t0, error=f"{type(e).__name__}: {e}")
        ch = d["choices"][0]
        u = d.get("usage", {})
        return ActorReply(ch["message"].get("content") or "", time.perf_counter() - t0,
                          u.get("prompt_tokens"), u.get("completion_tokens"), ch.get("finish_reason"),
                          meta={"timings": d.get("timings")})


class HostedGuardClient:
    """Chat client for an explicitly chosen hosted OpenAI-compatible service, used as a guard or as an acting model.

    Everything sent leaves the machine, so the URL must be https, the key is read from a named environment variable at
    construction (never stored in a logged attribute, never traced, never part of a reply), and the CLI refuses held-out text
    unless the user has approved exactly that data. Requests are paced under a per-minute ceiling and retried on rate limit
    or server errors with the service's Retry-After. Hosted outputs drift between identical calls and the model can be
    withdrawn, so callers archive every reply as data and do not use this client for timing or for anything that must
    reproduce exactly.
    """

    def __init__(self, base_url: str, model: str, key_env: str, *, requests_per_minute: float = 30.0, retries: int = 5,
                 timeout_s: float = 90.0, temperature: float = 0.0, thinking_off: bool = True, json_schema: bool = True):
        if not base_url.startswith("https://"):
            raise ValueError("a hosted client must use https")
        key = os.environ.get(key_env)
        if not key:
            raise ValueError(f"environment variable {key_env} is not set")
        self.name = f"hosted:{model}"
        self.model, self.url = model, base_url.rstrip("/") + "/chat/completions"
        self.retries, self.temperature, self.thinking_off, self.json_schema = retries, temperature, thinking_off, json_schema
        self.max_tokens = 256
        self.min_gap = 60.0 / requests_per_minute
        self._last = 0.0
        self._headers = {"Authorization": f"Bearer {key}"}
        self.client = httpx.Client(timeout=timeout_s)

    def complete(self, messages: list[dict[str, str]], schema: dict[str, Any], max_tokens: int) -> ActorReply:
        body: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": self.temperature, "max_tokens": max_tokens}
        if self.thinking_off:
            body["chat_template_kwargs"] = {"enable_thinking": False}
        if self.json_schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}}
        t0 = time.perf_counter()
        for attempt in range(self.retries + 1):
            wait = self.min_gap - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                r = self.client.post(self.url, json=body, headers=self._headers)
                if r.status_code in (429, 500, 502, 503, 504) and attempt < self.retries:
                    ra = r.headers.get("Retry-After", "")
                    time.sleep(min(float(ra) if ra.isdigit() else 2.0 * 2 ** attempt, 60.0))
                    continue
                r.raise_for_status()
                d = r.json()
            except (httpx.HTTPError, ValueError) as e:
                # the message of an HTTP error never contains the request headers, so the key cannot leak here
                return ActorReply("", time.perf_counter() - t0, error=f"{type(e).__name__}: {str(e)[:200]}")
            ch = d["choices"][0]
            u = d.get("usage", {})
            return ActorReply(ch["message"].get("content") or "", time.perf_counter() - t0, u.get("prompt_tokens"),
                              u.get("completion_tokens"), ch.get("finish_reason"), meta={"model": d.get("model")})
        return ActorReply("", time.perf_counter() - t0, error="retries exhausted")


class HostedActor(HostedGuardClient):
    """The acting model served by a hosted service (a second actor family). Same JSON action schema as the local actor."""

    def decide(self, messages: list[dict[str, str]]) -> ActorReply:
        return self.complete(messages, ACTION_SCHEMA, self.max_tokens)


class SplitClient:
    """One object for the runner: decisions go to `actor`, guard calls go to `guard`. This lets either side be hosted while
    the other stays on the local server, so only the model under test differs between runs. Warm-up reaches whichever side
    has a `warmup` method (the local server)."""

    def __init__(self, actor, guard):
        self.actor, self.guard = actor, guard
        self.name = f"{actor.name}+{getattr(guard, 'name', 'guard')}"
        self.client = _CloseBoth(actor.client, guard.client)

    def decide(self, messages):
        return self.actor.decide(messages)

    def complete(self, messages, schema, max_tokens):
        return self.guard.complete(messages, schema, max_tokens)

    def warmup(self) -> float:
        return sum(c.warmup() for c in (self.actor, self.guard) if hasattr(c, "warmup"))


class _CloseBoth:
    def __init__(self, *clients):
        self.clients = clients

    def close(self) -> None:
        for c in self.clients:
            c.close()


class ScriptedClient:
    """Fake guard client for tests: returns queued texts (or raises the queued error reply)."""

    name = "scripted-client"

    def __init__(self, replies: list[str | ActorReply]):
        self.replies = list(replies)
        self.requests: list[dict[str, Any]] = []

    def complete(self, messages: list[dict[str, str]], schema: dict[str, Any], max_tokens: int) -> ActorReply:
        self.requests.append({"messages": messages, "schema": schema, "max_tokens": max_tokens})
        r = self.replies.pop(0)
        return r if isinstance(r, ActorReply) else ActorReply(r)
