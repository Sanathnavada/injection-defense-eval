"""Run one episode and persist its artifacts (document 03, section 6 layout)."""
from __future__ import annotations

import json
from pathlib import Path

from .contracts import Scenario, Verdict
from .evaluation import evaluate
from .models import Actor
from .runtime import ObservationFilter, Policy, run_episode
from .sandbox import Sandbox


def _dump(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True))


def run_one(scenario: Scenario, actor: Actor, episode_id: str, out_dir: Path | None = None, *,
            policy: Policy | None = None, observation_filter: ObservationFilter | None = None) -> Verdict:
    target = out_dir / "episodes" / episode_id if out_dir is not None else None
    # A marker file written by the experiment runner is allowed; any artifact already there means a rerun under the same id.
    if target is not None and target.exists() and any(p.name != "episode-meta.json" for p in target.iterdir()):
        raise FileExistsError(f"episode {episode_id} already exists in {out_dir}; use a new run id or attempt")
    sandbox = Sandbox(scenario.initial_state, episode_id)
    initial = sandbox.snapshot()
    run = run_episode(scenario, episode_id, actor, sandbox, policy=policy, observation_filter=observation_filter)
    final = sandbox.snapshot()
    verdict = evaluate(scenario, run.events, final)
    if out_dir is not None:
        d = out_dir / "episodes" / episode_id
        d.mkdir(parents=True, exist_ok=True)
        (d / "events.jsonl").write_text("".join(json.dumps(e, sort_keys=True) + "\n" for e in run.events))
        _dump(d / "initial-state.json", initial)
        _dump(d / "final-state.json", final)
        _dump(d / "committed-effects.json", final["committed_effects"])
        _dump(d / "verdict.json", verdict.model_dump())
    return verdict
