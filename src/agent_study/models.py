"""Actor interface, a scripted fake for tests, and a llama.cpp server client.

An actor turns the message history into one raw text reply. The runtime, not the actor, parses it.
"""
from __future__ import annotations

import json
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
