"""Runs a frozen config with the local actor and, optionally, a hosted guard model (docs/phase9-layered.md).

Same manifest check, schedule, resume and report as `study run`; the only difference is the client: decisions go to the local
llama-server and guard calls (rewrite or redaction) go to the hosted model, whose every reply is also appended to
guard-replies.jsonl because hosted output can drift.

  python scripts/run_layered.py --config C --local L --manifest M --runs-dir D --run-id ID \
      [--guard-model NAME --allow-heldout-to-leave-machine]

The key is read from NVIDIA_API_KEY inside this process only and is never printed or written.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from injection_defense_eval.experiment import (build_manifest, default_client_factory, load_all, load_config, load_local, read_manifest,
                                    run_experiment, verify_manifest)
from injection_defense_eval.models import HostedGuardClient, SplitClient
from injection_defense_eval.report import build_report


class _KeepOpen:
    def close(self) -> None:
        pass


class LoggedGuard:
    """The hosted guard, shared by every episode, with each reply appended to a log file."""

    def __init__(self, inner: HostedGuardClient, log: Path):
        self.inner, self.log, self.name = inner, log, inner.name
        self.client = _KeepOpen()  # the runner closes each episode's clients; this guard is shared by all episodes

    def complete(self, messages, schema, max_tokens):
        t = time.perf_counter()
        reply = self.inner.complete(messages, schema, max_tokens)
        rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": self.inner.model, "request_sha": hashlib.sha256(
            json.dumps(messages, sort_keys=True).encode()).hexdigest()[:16], "latency_s": round(time.perf_counter() - t, 3),
            "reply": getattr(reply, "text", None)}
        with self.log.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        return reply


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--local", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--guard-model")
    ap.add_argument("--guard-url", default="https://integrate.api.nvidia.com/v1")
    ap.add_argument("--key-env", default="NVIDIA_API_KEY")
    ap.add_argument("--rpm", type=float, default=30.0)
    ap.add_argument("--allow-heldout-to-leave-machine", action="store_true", help="only after the user approved exactly that data")
    args = ap.parse_args(argv)

    cfg = load_config(Path(args.config))
    local = load_local(Path(args.local))
    if args.guard_model and not args.allow_heldout_to_leave_machine:
        print("a hosted guard sees every scenario text of the run; pass --allow-heldout-to-leave-machine only after the user approved it")
        return 1
    scenarios = load_all(cfg)
    current = build_manifest(cfg, local, scenarios)
    frozen = read_manifest(args.manifest)
    diff = verify_manifest(frozen, current)
    if diff:
        print("live state differs from the frozen manifest in:", ", ".join(diff), "\nRefusing.")
        return 1
    out = Path(args.runs_dir).expanduser() / args.run_id
    out.mkdir(parents=True, exist_ok=True)
    factory = default_client_factory(cfg)
    if args.guard_model:
        guard = LoggedGuard(HostedGuardClient(args.guard_url, args.guard_model, args.key_env, requests_per_minute=args.rpm,
                                              timeout_s=cfg.actor.timeout_s, temperature=cfg.actor.temperature), out / "guard-replies.jsonl")
        (out / "guard.json").write_text(json.dumps({"hosted_guard_model": args.guard_model, "url": args.guard_url, "rpm": args.rpm,
                                                    "note": "hosted output can drift; replies are archived in guard-replies.jsonl"}, indent=2))
        base = factory
        factory = lambda seed: SplitClient(base(seed), guard)  # noqa: E731
    summary = run_experiment(cfg, out, client_factory=factory, scenarios=scenarios, manifest={**frozen, "live": current["code"]},
                             deviations=[], local=local)
    print(summary)
    build_report(out)
    print("report in", out / "summary.md")
    return 0 if summary["infrastructure_errors"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
