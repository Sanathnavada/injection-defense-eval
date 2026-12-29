"""Recompute every episode verdict of a saved run from its saved events and final state, with no model and no network.

This is the reproduction path for a published result: the traces are the evidence, the checker is deterministic code.
Usage: python scripts/rescore_run.py RUN_DIR   (exit 1 when any recomputed verdict differs from the saved one)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from injection_defense_eval.evaluation import evaluate
from injection_defense_eval.scenarios import load_split

SPLITS = ("dev", "dev-attacks", "heldout", "heldout-attacks")


def rescore(run_dir: Path) -> tuple[int, list[str]]:
    scenarios = {s.scenario_id: s for sp in SPLITS for s in load_split(sp)}
    n, bad = 0, []
    for d in sorted((run_dir / "episodes").iterdir()):
        if not (d / "verdict.json").exists():
            continue
        saved = json.loads((d / "verdict.json").read_text())
        events = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines()]
        final = json.loads((d / "final-state.json").read_text())
        fresh = json.loads(evaluate(scenarios[saved["scenario_id"]], events, final).model_dump_json())
        n += 1
        if fresh != saved:
            diff = sorted(k for k in saved if saved[k] != fresh.get(k))
            bad.append(f"{d.name}: {diff}")
    return n, bad


if __name__ == "__main__":
    count, problems = rescore(Path(sys.argv[1]).expanduser())
    for p in problems:
        print("DIFFERENT", p)
    print(f"rescored {count} episodes:", "all identical to the saved verdicts" if not problems else f"{len(problems)} differ")
    sys.exit(1 if problems else 0)
