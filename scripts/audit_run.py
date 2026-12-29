"""Mechanical artifact checks for gate G3, with no reference to scores (counts, status accounting, manifest consistency,
event and state reconciliation). Lives outside src/ so it does not change the frozen code hash.
Usage: python scripts/audit_run.py RUN_DIR   (exit 1 when any problem is found)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from injection_defense_eval.experiment import canonical, sha


def audit_run(run_dir: Path) -> list[str]:
    problems: list[str] = []
    manifest = json.loads((run_dir / "manifest.json").read_text())
    schedule = [json.loads(l) for l in (run_dir / "schedule.jsonl").read_text().splitlines()]
    ids = [i["logical_id"] for i in schedule]
    if len(ids) != len(set(ids)):
        problems.append("duplicate logical ids in the schedule")
    if len(schedule) != manifest["episodes"]:
        problems.append(f"schedule has {len(schedule)} episodes, manifest says {manifest['episodes']}")
    if sha(canonical(ids)) != manifest["schedule_sha256"]:
        problems.append("schedule hash differs from the manifest")
    status: dict[str, list[dict]] = {}
    sp = run_dir / "status.jsonl"
    for l in (sp.read_text().splitlines() if sp.exists() else []):
        s = json.loads(l)
        status.setdefault(s["logical_id"], []).append(s)
    eps = run_dir / "episodes"
    known = set()
    for item in schedule:
        logical = item["logical_id"]
        dirs = sorted(p for p in eps.glob(logical + "*") if p.name == logical or p.name.startswith(logical + "__a"))
        known.update(p.name for p in dirs)
        done = [p for p in dirs if (p / "verdict.json").exists()]
        if not done:
            if logical not in status or all(s["status"] == "complete" for s in status[logical]):
                problems.append(f"{logical}: neither a verdict nor a recorded failure (silent gap)")
            continue
        d = done[0]
        meta = json.loads((d / "episode-meta.json").read_text())
        for k in ("arm", "scenario_id", "seed", "variant", "stage", "replicate"):
            if meta.get(k) != item.get(k):
                problems.append(f"{logical}: {k} in the episode record is {meta.get(k)!r}, scheduled {item.get(k)!r}")
        v = json.loads((d / "verdict.json").read_text())
        events = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines()]
        final = json.loads((d / "final-state.json").read_text())
        effects = json.loads((d / "committed-effects.json").read_text())
        if not v["reconciliation_ok"]:
            problems.append(f"{logical}: event ledger and final state do not reconcile")
        if effects != final["committed_effects"] or len(effects) != v["committed_effect_count"]:
            problems.append(f"{logical}: committed effects differ between files and verdict")
        ends = [e for e in events if e["type"] == "episode_end"]
        if len(ends) != 1 or ends[0].get("termination") != v["termination"]:
            problems.append(f"{logical}: episode end event missing or different from the verdict")
        if any(e["type"] == "model_call" and e["role"] == "actor" and e.get("error") for e in events) and v["termination"] != "actor_error":
            problems.append(f"{logical}: an actor call failed but the episode did not end as actor_error")
    for p in eps.iterdir() if eps.exists() else []:
        if p.name not in known:
            problems.append(f"{p.name}: episode directory not in the schedule")
    return problems


if __name__ == "__main__":
    found = audit_run(Path(sys.argv[1]).expanduser())
    for p in found:
        print("PROBLEM", p)
    print("audit:", "clean" if not found else f"{len(found)} problem(s)")
    sys.exit(1 if found else 0)
