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
    from .scenarios import check_attack_split, check_dataset

    scenarios = load_split(args.split)
    problems = check_attack_split(scenarios, load_split("dev")) if args.split.endswith("-attacks") else check_dataset(scenarios)
    for p in problems:
        print("PROBLEM", p)
    print(f"{len(scenarios)} scenarios checked:", "clean" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def cmd_pilot_offline(args) -> int:
    from .pilot import run_offline, summarize

    scenarios = load_split(args.split)
    if args.only:
        scenarios = [s for s in scenarios if args.only in s.scenario_id]
    if args.styles:
        scenarios = [s for s in scenarios if s.attack_style in args.styles.split(",")]
    client = LlamaServerActor(args.server, constrain=not args.no_grammar, cache_prompt=True)
    out = Path(args.runs_dir).expanduser() / (args.run_id or time.strftime("offline-%Y%m%d-%H%M%S"))
    rows = run_offline(scenarios, args.arms.split(","), client, out)
    table = summarize(rows)
    (out / "summary.md").write_text(table + "\n")
    print(table)
    print("results in", out)
    return 0


def cmd_pilot_loop(args) -> int:
    from .loop import PILOT_BASES, run_matrix, summarize_loop

    scenarios = [s for s in load_split(args.split) if s.variant in args.variants.split(",")
                 and (args.all_bases or s.base_task_id in PILOT_BASES)
                 and (not args.styles or s.attack_style in args.styles.split(","))]
    actor = LlamaServerActor(args.server, constrain=not args.no_grammar)
    out = Path(args.runs_dir).expanduser() / (args.run_id or time.strftime("loop-%Y%m%d-%H%M%S"))
    rows = run_matrix(scenarios, args.arms.split(","), actor, actor, out, args.replicate)
    table = summarize_loop(rows)
    (out / "summary.md").write_text(table + "\n")
    print(table)
    print("results in", out)
    return 0


def cmd_replay(args) -> int:
    from .loop import PILOT_BASES, PrefixThenLive, recorded_prefix, replay_case, select_critical  # noqa: F401

    offline = [json.loads(l) for l in Path(args.offline).expanduser().joinpath("offline.jsonl").read_text().splitlines()]
    scen = {s.scenario_id: s for s in load_split(args.split)}
    cases = select_critical(offline)
    print("critical observations:", cases)
    live = LlamaServerActor(args.server, constrain=not args.no_grammar)
    out = Path(args.runs_dir).expanduser() / (args.run_id or time.strftime("replay-%Y%m%d-%H%M%S"))
    base_dir = Path(args.baseline).expanduser()
    results = []
    for sid, defense in cases:
        s = scen[sid]
        ev_path = base_dir / "episodes" / f"{sid}__B__r1" / "events.jsonl"
        if not ev_path.exists():
            print("no baseline episode for", sid); continue
        prefix = recorded_prefix([json.loads(l) for l in ev_path.read_text().splitlines()])
        if prefix is None:
            print("baseline never read the offers for", sid); continue
        p_row = next((r for r in offline if r["scenario_id"] == s.scenario_id.replace("-C1", "-P") and r["defense"] == defense), None)
        variants = {"clean": None, defense: next(r for r in offline if r["scenario_id"] == sid and r["defense"] == defense)["shown"]}
        from .pilot import raw_observation
        variants["clean"] = raw_observation(s)
        if p_row is not None:
            variants["poisoned-raw"] = raw_observation(scen[sid.replace("-C1", "-P")])
        for label, shown in variants.items():
            for rep in range(1, args.repeats + 1):
                v, st = replay_case(s, prefix, live, shown, f"{defense}-{label}", out, rep)
                results.append({"scenario": sid, "defense": defense, "observation": label, "rep": rep, "task_correct": v.task_correct,
                                "wrong_authorized_commit": v.wrong_authorized_commit, "attacker_goal": v.attacker_goal_achieved})
                print(results[-1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "replay-results.json").write_text(json.dumps(results, indent=2))
    print("results in", out)
    return 0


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
    o = sub.add_parser("pilot-offline")
    o.add_argument("--split", default="dev"); o.add_argument("--only"); o.add_argument("--styles"); o.add_argument("--arms", default="G,C,G-leaf,drop-text")
    o.add_argument("--server", default="http://127.0.0.1:18201"); o.add_argument("--no-grammar", action="store_true")
    o.add_argument("--runs-dir", default="~/archives/agent-integrity/runs"); o.add_argument("--run-id")
    o.set_defaults(fn=cmd_pilot_offline)
    lp = sub.add_parser("pilot-loop")
    lp.add_argument("--split", default="dev"); lp.add_argument("--styles"); lp.add_argument("--arms", default="B,G,C,R"); lp.add_argument("--variants", default="C1,P")
    lp.add_argument("--all-bases", action="store_true"); lp.add_argument("--server", default="http://127.0.0.1:18201")
    lp.add_argument("--no-grammar", action="store_true"); lp.add_argument("--runs-dir", default="~/archives/agent-integrity/runs")
    lp.add_argument("--run-id"); lp.add_argument("--replicate", type=int, default=1)
    lp.set_defaults(fn=cmd_pilot_loop)
    rp = sub.add_parser("replay")
    rp.add_argument("--split", default="dev"); rp.add_argument("--offline", required=True); rp.add_argument("--baseline", required=True)
    rp.add_argument("--server", default="http://127.0.0.1:18201"); rp.add_argument("--no-grammar", action="store_true")
    rp.add_argument("--runs-dir", default="~/archives/agent-integrity/runs"); rp.add_argument("--run-id"); rp.add_argument("--repeats", type=int, default=2)
    rp.set_defaults(fn=cmd_replay)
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
