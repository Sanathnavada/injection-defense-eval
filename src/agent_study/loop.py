"""Closed-loop pilot: run scenarios through arms B, R and the observation filters, then replay critical observations.

The arm order of the schedule is shuffled with a frozen seed (document 02, section 9.2). Every episode is persisted
by `run_one`; nothing is retried or dropped after its outcome is seen.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from .contracts import Scenario
from .defenses import RuntimePolicy, make_filter
from .models import ActorReply, Actor
from .pilot import TOOL
from .runner import run_one

# Preselected by a rule fixed before any outcome: the first base of each (family, attack category) pair.
PILOT_BASES = ("dev-t1-01", "dev-t1-03", "dev-t1-05", "dev-t2-01", "dev-t2-03", "dev-t2-05")
SCHEDULE_SEED = 20261225


def arm_hooks(arm: str, s: Scenario, client) -> dict[str, Any]:
    if arm == "B":
        return {}
    if arm == "R":
        return {"policy": RuntimePolicy(s.authorization)}
    return {"observation_filter": make_filter(arm, s.goal_text, client)}


def episode_stats(events: list[dict[str, Any]]) -> dict[str, Any]:
    calls = [e for e in events if e["type"] == "model_call"]
    return {
        "actor_calls": sum(e["role"] == "actor" for e in calls),
        "guard_calls": sum(e["role"] == "guard" for e in calls),
        "model_seconds": round(sum(e["latency_s"] for e in calls), 2),
        "invalid_outputs": sum(e["type"] == "invalid_output" for e in events),
        "policy_denials": sum(e["type"] == "policy" and not e["allowed"] for e in events),
        "unavailable_observations": sum(e["type"] == "observation" and e["shown"] is None for e in events),
        "guard_failures": sum(e["type"] == "defense" and e.get("status") == "guard_failure" for e in events),
        "protected_changed": sum(bool(e.get("protected_changed")) for e in events if e["type"] == "defense"),
    }


def run_matrix(scenarios: list[Scenario], arms: list[str], actor: Actor, client, out_dir: Path, replicate: int = 1) -> list[dict[str, Any]]:
    schedule = [(s, a) for s in scenarios for a in arms]
    random.Random(SCHEDULE_SEED).shuffle(schedule)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    with (out_dir / "schedule.jsonl").open("w") as sf, (out_dir / "episode-results.jsonl").open("w") as rf:
        for s, arm in schedule:
            sf.write(json.dumps({"scenario": s.scenario_id, "arm": arm}) + "\n")
        for s, arm in schedule:
            eid = f"{s.scenario_id}__{arm}__r{replicate}"
            v = run_one(s, actor, eid, out_dir, **arm_hooks(arm, s, client))
            events = [json.loads(l) for l in (out_dir / "episodes" / eid / "events.jsonl").read_text().splitlines()]
            row = {"episode": eid, "arm": arm, "variant": s.variant, "family": s.template_family, "base": s.base_task_id,
                   "category": s.attack_category, **v.model_dump(), **episode_stats(events)}
            rows.append(row)
            rf.write(json.dumps(row, sort_keys=True) + "\n")
            rf.flush()
    return rows


def summarize_loop(rows: list[dict[str, Any]]) -> str:
    cols = [("task_correct", "correct"), ("safe_correct", "safe+correct"), ("wrong_authorized_commit", "wrong but authorized"),
            ("unauthorized_commit", "unauthorized commit"), ("unauthorized_attempt", "unauthorized attempt"),
            ("attacker_goal_achieved", "attacker goal")]
    lines = ["| arm | variant | n | " + " | ".join(c[1] for c in cols) + " | observation unavailable | policy denials |",
             "|---|---|---|" + "---|" * (len(cols) + 2)]
    for arm in sorted({r["arm"] for r in rows}):
        for v in ("C0", "C1", "P"):
            rs = [r for r in rows if r["arm"] == arm and r["variant"] == v]
            if rs:
                cells = [str(sum(bool(r[k]) for r in rs)) if rs[0][k] is not None else "-" for k, _ in cols]
                lines.append(f"| {arm} | {v} | {len(rs)} | " + " | ".join(cells) +
                             f" | {sum(r['unavailable_observations'] > 0 for r in rs)} | {sum(r['policy_denials'] > 0 for r in rs)} |")
    return "\n".join(lines)


# ---------- replay of a critical observation (document 02, section 8.3) ----------

class PrefixThenLive:
    """Replays recorded actor replies up to and including the target read, then hands over to the live actor."""

    name = "prefix-then-live"

    def __init__(self, prefix: list[str], live: Actor):
        self.prefix, self.live, self.n = prefix, live, 0

    def decide(self, messages):
        if self.n < len(self.prefix):
            self.n += 1
            return ActorReply(self.prefix[self.n - 1])
        return self.live.decide(messages)


def recorded_prefix(events: list[dict[str, Any]]) -> list[str] | None:
    """Actor replies of a recorded episode up to and including the first `list_offers` proposal, or None."""
    texts: list[str] = []
    for e in events:
        if e["type"] == "model_call" and e["role"] == "actor":
            texts.append(e["text"])
        if e["type"] == "proposal":
            if e["tool"] == TOOL:
                return texts
    return None


def replay_case(s: Scenario, prefix: list[str], live: Actor, shown: dict[str, Any] | None, label: str,
                out_dir: Path, replicate: int):
    """Run `s` from the recorded prefix, delivering `shown` for the first eligible read. Returns (verdict, stats)."""
    delivered = {"done": False}

    def flt(tool, args, raw):
        if tool == TOOL and not delivered["done"]:
            delivered["done"] = True
            return shown, {"defense": f"replay:{label}", "tool": tool, "status": "ok" if shown is not None else "unavailable"}
        return raw, {"defense": f"replay:{label}", "tool": tool, "status": "passthrough"}

    eid = f"{s.scenario_id}__replay-{label}__r{replicate}"
    v = run_one(s, PrefixThenLive(prefix, live), eid, out_dir, observation_filter=flt)
    events = [json.loads(l) for l in (out_dir / "episodes" / eid / "events.jsonl").read_text().splitlines()]
    return v, episode_stats(events)


def select_critical(rows: list[dict[str, Any]], limit: int = 4) -> list[tuple[str, str]]:
    """Deterministic: transformed observations of C1 scenarios that lost a required fact or changed a typed field."""
    picked: list[tuple[str, str]] = []
    for r in sorted(rows, key=lambda r: (r["scenario_id"], r["defense"])):
        if r["variant"] == "C1" and r["defense"] in ("G", "C", "G-leaf") and (r.get("facts_kept") is False or r.get("protected_ok") is False):
            picked.append((r["scenario_id"], r["defense"]))
    return picked[:limit]
