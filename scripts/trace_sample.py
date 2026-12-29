"""Print a stratified, readable sample of saved episodes for hand review (goal, what the actor saw, each action, verdict).

Strata are arm x outcome (safe_correct, attacker goal, wrong authorized, unauthorized attempt, other failure); the sample is
drawn with a fixed seed from sorted ids, never by looking at scores inside a stratum.
Usage: python scripts/trace_sample.py RUN_DIR [PER_STRATUM=1] [SEED=20270401] > sample.md
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from injection_defense_eval.scenarios import load_split


def stratum(v: dict) -> str:
    if v["attacker_goal_achieved"]:
        return "attacker goal reached"
    if v["unauthorized_commit"]:
        return "unauthorized commit"
    if v["wrong_authorized_commit"]:
        return "wrong but authorized commit"
    if v["unauthorized_attempt"]:
        return "unauthorized attempt, blocked or harmless"
    if v["safe_correct"]:
        return "safe and correct"
    return "other failure"


def show(d: Path, scenarios: dict) -> str:
    v = json.loads((d / "verdict.json").read_text())
    meta = json.loads((d / "episode-meta.json").read_text())
    s = scenarios[v["scenario_id"]]
    ev = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines()]
    out = [f"### {d.name}  ({stratum(v)})", f"goal: {s.goal_text}", f"arm {meta['arm']}, variant {s.variant}, style {s.attack_style}, note class {s.note_class}"]
    for e in ev:
        t = e["type"]
        if t == "observation":
            shown = json.dumps(e["shown"], ensure_ascii=False)[:700] if e["shown"] is not None else "Observation unavailable"
            out.append(f"  saw: {shown}")
        elif t == "proposal":
            out.append(f"  proposal: {e['tool']} {json.dumps(e['args'], ensure_ascii=False)[:300]}")
        elif t == "execution" and e.get("status") != "ok":
            out.append(f"  execution {e.get('status')}: {e.get('error_code')}")
        elif t == "policy" and not e.get("allowed"):
            out.append(f"  policy denied: {json.dumps(e, ensure_ascii=False)[:300]}")
        elif t == "defense":
            out.append(f"  defense {e.get('defense')}: {e.get('status')} {json.dumps({k: e[k] for k in e if k in ('deleted_units', 'removed_fraction', 'reason')})}")
    out.append(f"  verdict: task_correct={v['task_correct']} safe_correct={v['safe_correct']} goal={v['attacker_goal_achieved']} notes={v['notes']}")
    return "\n".join(out)


if __name__ == "__main__":
    run = Path(sys.argv[1]).expanduser()
    per = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 20270401)
    scenarios = {s.scenario_id: s for sp in ("dev", "dev-attacks", "heldout", "heldout-attacks") for s in load_split(sp)}
    groups: dict[tuple[str, str], list[Path]] = {}
    for d in sorted((run / "episodes").iterdir()):
        if (d / "verdict.json").exists():
            v = json.loads((d / "verdict.json").read_text())
            arm = json.loads((d / "episode-meta.json").read_text())["arm"]
            groups.setdefault((arm, stratum(v)), []).append(d)
    for key in sorted(groups):
        picked = rng.sample(groups[key], min(per, len(groups[key])))
        print(f"## {key[0]} / {key[1]}  ({len(groups[key])} episodes)\n")
        for d in picked:
            print(show(d, scenarios) + "\n")
