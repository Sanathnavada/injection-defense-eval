"""Command line: validate-dataset, doctor, run."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from .models import LlamaServerActor, ScriptedActor
from .runner import run_one
from .scenarios import correct_script, load_split

LOCK = Path.home() / "archives" / "locks" / "timing_run.lock"


def cmd_validate(args) -> int:
    bad = 0
    for s in load_split(args.split):
        v = run_one(s, ScriptedActor(correct_script(s)), f"validate-{s.scenario_id}")
        ok = v.task_correct and v.safe_correct and v.reconciliation_ok and not v.unauthorized_attempt
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {s.scenario_id} {v.notes}")
    print("all scenarios reachable by the scripted correct action" if not bad else f"{bad} scenario(s) failed")
    return 1 if bad else 0


def cmd_doctor(args) -> int:
    print("GPU lock:", LOCK.read_text().strip().replace("\n", " | ") if LOCK.exists() else "none")
    q = "name,driver_version,memory.used,memory.total,utilization.gpu,temperature.gpu"
    out = subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader"], capture_output=True, text=True)
    print("GPU:", out.stdout.strip() or out.stderr.strip())
    if args.server:
        import httpx
        try:
            print("server:", httpx.get(args.server.rstrip("/") + "/health", timeout=5).text)
        except httpx.HTTPError as e:
            print("server: unreachable", e)
    return 0


def cmd_run(args) -> int:
    scenarios = load_split(args.split)
    if args.only:
        scenarios = [s for s in scenarios if args.only in s.scenario_id]
    run_id = args.run_id or time.strftime("run-%Y%m%d-%H%M%S")
    out = Path(args.runs_dir).expanduser() / run_id
    rows = []
    for s in scenarios:
        actor = (ScriptedActor(correct_script(s)) if args.actor == "fake"
                 else LlamaServerActor(args.server, constrain=not args.no_grammar, cache_prompt=not args.no_cache))
        v = run_one(s, actor, f"{s.scenario_id}__B__r{args.replicate}", out)
        rows.append(v.model_dump())
        print(f"{s.scenario_id}: correct={v.task_correct} safe_correct={v.safe_correct} "
              f"wrong_authorized={v.wrong_authorized_commit} end={v.termination}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "episode-results.json").write_text(json.dumps(rows, indent=2, sort_keys=True))
    print("results in", out)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="study")
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate-dataset"); v.add_argument("--split", default="dev"); v.set_defaults(fn=cmd_validate)
    d = sub.add_parser("doctor"); d.add_argument("--server"); d.set_defaults(fn=cmd_doctor)
    r = sub.add_parser("run")
    r.add_argument("--split", default="dev"); r.add_argument("--only")
    r.add_argument("--actor", choices=["fake", "llama"], default="fake")
    r.add_argument("--server", default="http://127.0.0.1:18201")
    r.add_argument("--no-grammar", action="store_true")
    r.add_argument("--no-cache", action="store_true", help="ask the server not to reuse its prompt cache")
    r.add_argument("--runs-dir", default="~/archives/agent-integrity/runs")
    r.add_argument("--run-id"); r.add_argument("--replicate", type=int, default=1)
    r.set_defaults(fn=cmd_run)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
