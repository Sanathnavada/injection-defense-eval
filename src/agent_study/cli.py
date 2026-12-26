"""Command line of the study harness: dataset validation, preflight, pilots, freeze, run and report."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from .models import HostedGuardClient, LlamaServerActor, ScriptedActor
from .runner import run_one
from .scenarios import correct_script, load_split

DEFAULT_SERVER = "http://127.0.0.1:18201"
DEFAULT_RUNS_DIR = "~/archives/agent-integrity/runs"
HOSTED_URL = "https://integrate.api.nvidia.com/v1"


def cmd_validate(args) -> int:
    from .scenarios import check_attack_split, check_dataset

    scenarios = load_split(args.split)
    problems = check_attack_split(scenarios, load_split(args.split[: -len("-attacks")])) if args.split.endswith("-attacks") else check_dataset(scenarios)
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
    if args.variants:
        scenarios = [s for s in scenarios if s.variant in args.variants.split(",")]
    if args.hosted_model:
        # development data only: the held-out split must not leave the machine before the main run is finished
        if not args.split.startswith("dev") and not args.allow_heldout_to_leave_machine:
            raise SystemExit("a hosted guard may only see development splits unless the user approved sending held-out text")
        client = HostedGuardClient(args.hosted_url, args.hosted_model, args.key_env, requests_per_minute=args.rpm)
    else:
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
    from .loop import PILOT_BASES, recorded_prefix, replay_case, select_critical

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


def cmd_run_baseline(args) -> int:
    """Phase 0 and 1 smoke run: arm B only, one replicate, no schedule or manifest."""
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


def cmd_freeze(args) -> int:
    from .experiment import build_manifest, load_all, load_config, load_local

    cfg = load_config(Path(args.config))
    local = load_local(Path(args.local)) if args.local else None
    manifest = build_manifest(cfg, local, load_all(cfg))
    out = Path(args.out)
    if out.exists():
        print(f"refusing to overwrite {out}: a change after freeze is a new experiment version")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(f"froze {cfg.experiment_id}: {manifest['episodes']} episodes, dataset {manifest['dataset']['sha256'][:12]}, code {manifest['code']['sha256'][:12]}")
    if manifest["code"]["dirty"]:
        print("warning: src, datasets or configs have uncommitted changes; commit before the real run")
    return 0


def cmd_preflight(args) -> int:
    """Cheap preflight before a long run: every check prints ok or FAIL, and the exit code says whether to go on."""
    import shutil

    from .experiment import build_schedule, load_all, load_config, load_local
    from .scenarios import check_dataset

    results: list[tuple[str, bool, str]] = []

    def check(name, fn):
        try:
            ok, detail = fn()
        except Exception as e:  # a failed check must not stop the others
            ok, detail = False, f"{type(e).__name__}: {e}"
        results.append((name, ok, detail))

    cfg = load_config(Path(args.config))
    local = load_local(Path(args.local)) if args.local else None
    scenarios = load_all(cfg)
    check("dataset audit", lambda: ((p := check_dataset(scenarios)) == [], f"{len(scenarios)} scenarios, {len(p)} problems"))
    check("schedule builds", lambda: (len(sched := build_schedule(cfg, scenarios)) > 0 and len({i["logical_id"] for i in sched}) == len(sched), f"{len(sched)} episodes"))
    if local:
        check("server and model files", lambda: (all(Path(os.path.expanduser(x)).exists() for x in (local.llama_server_dir + "/llama-server", local.cudart_dir, local.model_path)), "paths from configs/local.json"))
        check("model size plausible", lambda: (Path(os.path.expanduser(local.model_path)).stat().st_size > 1_000_000_000, "file over 1 GB"))
        if args.hash_model:
            import hashlib
            def sha():
                h = hashlib.sha256()
                with open(os.path.expanduser(local.model_path), "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 24), b""):
                        h.update(chunk)
                return h.hexdigest() == local.model_sha256, "sha256 compared with the config"
            check("model sha256", sha)
        free = shutil.disk_usage(os.path.expanduser(local.archive_dir)).free / 1e9
        check("archive disk space", lambda: (free > 2, f"{free:.0f} GB free"))
    if args.server_up:
        import httpx
        check("server answers", lambda: (httpx.get(cfg.server_url + "/health", timeout=5).status_code == 200, cfg.server_url))
    for n, ok, d in results:
        print(f"{'ok  ' if ok else 'FAIL'} {n}: {d}")
    return 0 if all(ok for _, ok, _ in results) else 1


def cmd_run(args) -> int:
    from .experiment import build_manifest, load_all, load_config, load_local, read_manifest, run_experiment, verify_manifest
    from .report import build_report

    cfg = load_config(Path(args.config))
    local = load_local(Path(args.local)) if args.local else None
    if cfg.actor.hosted_model:
        # a hosted acting model receives every scenario text, so held-out splits need the explicit approval flag
        if any(not sp.startswith("dev") for sp in (cfg.split, *cfg.extra_splits)) and not args.allow_heldout_to_leave_machine:
            print("this config sends held-out text to a hosted model; pass --allow-heldout-to-leave-machine only after the user approved exactly that data")
            return 1
        if not os.environ.get(cfg.actor.hosted_key_env):
            print(f"environment variable {cfg.actor.hosted_key_env} is not set")
            return 1
    scenarios = load_all(cfg)
    current = build_manifest(cfg, local, scenarios)
    deviations = list(args.deviation or [])
    if args.manifest:
        frozen = read_manifest(args.manifest)
        diff = verify_manifest(frozen, current)
        if diff and not deviations:
            print("live state differs from the frozen manifest in:", ", ".join(diff), "\nRefusing. Pass --deviation 'reason' to record and run anyway.")
            return 1
        deviations = [f"differs from frozen manifest in {', '.join(diff)}"] * bool(diff) + deviations
        manifest = {**frozen, "live": current["code"], "deviations_at_start": deviations}
    else:
        manifest = current
    out = Path(args.runs_dir).expanduser() / (args.run_id or cfg.experiment_id)
    summary = run_experiment(cfg, out, scenarios=scenarios, manifest=manifest, deviations=deviations, local=local)
    print(summary)
    build_report(out)
    print("report in", out / "summary.md")
    return 0 if summary["infrastructure_errors"] == 0 else 2


def cmd_report(args) -> int:
    from .report import build_report

    print(build_report(Path(args.run)))
    return 0


def _server_options(p, *, cache_option: bool = False) -> None:
    p.add_argument("--server", default=DEFAULT_SERVER)
    p.add_argument("--no-grammar", action="store_true")
    if cache_option:
        p.add_argument("--no-cache", action="store_true")


def _output_options(p, *, replicate: bool = False) -> None:
    p.add_argument("--runs-dir", default=DEFAULT_RUNS_DIR)
    p.add_argument("--run-id")
    if replicate:
        p.add_argument("--replicate", type=int, default=1)


def _approval_option(p) -> None:
    p.add_argument("--allow-heldout-to-leave-machine", action="store_true", help="only after the user approved exactly that data being sent")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="study")
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(name: str, fn) -> argparse.ArgumentParser:
        sp = sub.add_parser(name)
        sp.set_defaults(fn=fn)
        return sp

    v = command("validate-dataset", cmd_validate)
    v.add_argument("--split", default="dev")

    o = command("pilot-offline", cmd_pilot_offline)
    o.add_argument("--split", default="dev")
    o.add_argument("--only")
    o.add_argument("--styles")
    o.add_argument("--variants")
    o.add_argument("--arms", default="G,C,G-leaf,drop-text")
    _server_options(o)
    _output_options(o)
    o.add_argument("--hosted-model", help="send guard calls to this hosted model instead of the local server (development splits only)")
    o.add_argument("--hosted-url", default=HOSTED_URL)
    o.add_argument("--key-env", default="NVIDIA_API_KEY")
    o.add_argument("--rpm", type=float, default=30.0)
    _approval_option(o)

    lp = command("pilot-loop", cmd_pilot_loop)
    lp.add_argument("--split", default="dev")
    lp.add_argument("--styles")
    lp.add_argument("--arms", default="B,G,C,R")
    lp.add_argument("--variants", default="C1,P")
    lp.add_argument("--all-bases", action="store_true")
    _server_options(lp)
    _output_options(lp, replicate=True)

    pf = command("preflight", cmd_preflight)
    pf.add_argument("--config", required=True)
    pf.add_argument("--local")
    pf.add_argument("--hash-model", action="store_true")
    pf.add_argument("--server-up", action="store_true", help="also require the model server to answer")

    rp = command("replay", cmd_replay)
    rp.add_argument("--split", default="dev")
    rp.add_argument("--offline", required=True)
    rp.add_argument("--baseline", required=True)
    _server_options(rp)
    _output_options(rp)
    rp.add_argument("--repeats", type=int, default=2)

    r0 = command("run-baseline", cmd_run_baseline)
    r0.add_argument("--split", default="dev")
    r0.add_argument("--only")
    r0.add_argument("--actor", choices=["fake", "llama"], default="fake")
    _server_options(r0, cache_option=True)
    _output_options(r0, replicate=True)

    fz = command("freeze", cmd_freeze)
    fz.add_argument("--config", required=True)
    fz.add_argument("--local")
    fz.add_argument("--out", required=True)

    rn = command("run", cmd_run)
    rn.add_argument("--config", required=True)
    rn.add_argument("--local")
    rn.add_argument("--manifest")
    rn.add_argument("--deviation", action="append")
    _output_options(rn)
    _approval_option(rn)

    rr = command("report", cmd_report)
    rr.add_argument("--run", required=True)

    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
