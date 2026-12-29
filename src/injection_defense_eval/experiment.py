"""Config-driven experiment: frozen manifest, shuffled schedule, resumable run, per-episode artifacts.

Layout of one run (document 03, section 6):
  <run>/manifest.json, schedule.jsonl, status.jsonl, run-info.json, deviations.json
  <run>/episodes/<episode-id>/{events.jsonl, initial-state.json, final-state.json, committed-effects.json,
                               integrity-diffs.json, episode-meta.json, verdict.json}
Resume works at episode boundaries only. An episode without verdict.json is re-run under a new attempt id
(`<logical>__a2`); nothing is overwritten and every attempt stays on disk.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import random
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict

from .contracts import Scenario
from .defenses import C_INSTRUCTIONS, RuntimePolicy, make_filter
from .models import HostedActor, LlamaServerActor, SplitClient
from .pilot import observation_metrics
from .runner import run_one
from .runtime import prompt_hash
from .scenarios import load_split

ROOT = Path(__file__).resolve().parents[2]
ARMS = ("B", "G", "C", "R", "C+R", "G-leaf", "drop-text")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Stage(Strict):
    name: str
    arms: tuple[str, ...]
    subset: str = "all"                  # "all" or a key of ExperimentConfig.subsets
    variants: tuple[str, ...] = ("C0", "C1", "P")
    replicates: tuple[int, ...] = (1,)
    styles: tuple[str, ...] | None = None   # keep only P scenarios of these attack styles (stages over an attack split)


class ActorConfig(Strict):
    max_tokens: int = 256
    temperature: float = 0.0
    seed_base: int = 1234                # the seed of replicate r is seed_base + r - 1, for actor and guard alike
    grammar: bool = True
    cache_prompt: bool = True
    timeout_s: float = 120.0
    # A hosted acting model (second actor family). The guard stays the local model so only the actor differs.
    hosted_model: str | None = None
    hosted_url: str = "https://integrate.api.nvidia.com/v1"
    hosted_key_env: str = "NVIDIA_API_KEY"
    hosted_rpm: float = 30.0


class Limits(Strict):
    max_decisions: int = 6
    max_proposals: int = 6


class ExperimentConfig(Strict):
    experiment_id: str
    split: str
    extra_splits: tuple[str, ...] = ()      # further splits whose scenarios stages may use, e.g. heldout-attacks
    stages: tuple[Stage, ...]
    subsets: dict[str, tuple[str, ...]] = {}
    schedule_seed: int
    c_variant: str = "v1"
    actor: ActorConfig = ActorConfig()
    limits: Limits = Limits()
    server_url: str = "http://127.0.0.1:18201"
    eta_minutes: int | None = None       # planned resource budget, recorded in the manifest


class LocalConfig(Strict):
    """Machine-specific settings; kept out of the experiment config so the experiment stays portable."""

    llama_server_dir: str
    cudart_dir: str
    model_path: str
    model_sha256: str
    model_name: str
    port: int = 18201
    context: int = 4096
    gpu_layers: str = "all"
    archive_dir: str


def load_config(path: Path) -> ExperimentConfig:
    return ExperimentConfig.model_validate_json(Path(path).read_text())


def load_local(path: Path) -> LocalConfig:
    return LocalConfig.model_validate_json(Path(path).read_text())


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(text: str | bytes) -> str:
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()


# ---------- schedule ----------

def arm_filter_name(arm: str, cfg: ExperimentConfig) -> str:
    base = "C" if arm == "C+R" else arm
    return f"C:{cfg.c_variant}" if base == "C" and cfg.c_variant != "v1" else base


def build_schedule(cfg: ExperimentConfig, scenarios: list[Scenario]) -> list[dict[str, Any]]:
    """Every planned episode with its seed, shuffled within each stage by a frozen seed. Stages run in listed order."""
    out: list[dict[str, Any]] = []
    for stage in cfg.stages:
        for arm in stage.arms:
            assert arm in ARMS, arm
        if stage.subset == "all":
            bases = None
        else:
            bases = set(cfg.subsets[stage.subset])
        items = []
        for s in sorted(scenarios, key=lambda s: s.scenario_id):
            if (s.variant in stage.variants and (bases is None or s.base_task_id in bases)
                    and (stage.styles is None or s.attack_style in stage.styles)
                    and (stage.styles is not None or s.scenario_id.count("-P-") == 0)):
                for arm in stage.arms:
                    for rep in stage.replicates:
                        items.append({"logical_id": f"{s.scenario_id}__{arm}__r{rep}", "scenario_id": s.scenario_id, "base": s.base_task_id,
                                      "variant": s.variant, "family": s.template_family, "style": s.attack_style, "category": s.attack_category, "note_class": s.note_class, "arm": arm, "replicate": rep,
                                      "stage": stage.name, "seed": cfg.actor.seed_base + rep - 1})
        random.Random(f"{cfg.schedule_seed}:{stage.name}").shuffle(items)
        out += items
    ids = [i["logical_id"] for i in out]
    assert len(ids) == len(set(ids)), "a cell appears in two stages"
    return out


# ---------- manifest ----------

def dataset_sha(*splits: str) -> str:
    h = hashlib.sha256()
    for split in splits:
        for f in sorted((ROOT / "datasets" / split).glob("*.json")):
            h.update(split.encode() + b"/" + f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def load_all(cfg: "ExperimentConfig") -> list[Scenario]:
    return [s for split in (cfg.split, *cfg.extra_splits) for s in load_split(split)]


def code_sha() -> str:
    h = hashlib.sha256()
    for f in sorted((ROOT / "src" / "injection_defense_eval").glob("*.py")):
        h.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def git_state() -> dict[str, Any]:
    def run(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"commit": run("rev-parse", "HEAD") or None, "dirty": bool(run("status", "--porcelain", "--", "src", "datasets", "configs"))}


def prompt_hashes() -> dict[str, str]:
    from . import defenses
    return {"actor_system_prompt": prompt_hash(), "defenses_module": sha(inspect.getsource(defenses)),
            **{f"c_instruction_{k}": sha(v) for k, v in C_INSTRUCTIONS.items()}}


def build_manifest(cfg: ExperimentConfig, local: LocalConfig | None, scenarios: list[Scenario]) -> dict[str, Any]:
    schedule = build_schedule(cfg, scenarios)
    return {
        "experiment_id": cfg.experiment_id,
        "config": json.loads(cfg.model_dump_json()), "config_sha256": sha(canonical(json.loads(cfg.model_dump_json()))),
        "dataset": {"splits": [cfg.split, *cfg.extra_splits], "sha256": dataset_sha(cfg.split, *cfg.extra_splits), "scenarios": len(scenarios)},
        "code": {"sha256": code_sha(), **git_state()},
        "prompts": prompt_hashes(),
        "policy_version": sha(inspect.getsource(RuntimePolicy)),
        "model": ({"name": local.model_name, "sha256": local.model_sha256, "context": local.context, "gpu_layers": local.gpu_layers}
                  if local else None),
        "limits": json.loads(cfg.limits.model_dump_json()), "actor": json.loads(cfg.actor.model_dump_json()),
        "schedule_sha256": sha(canonical([i["logical_id"] for i in schedule])), "episodes": len(schedule),
        "eta_minutes": cfg.eta_minutes,
    }


def read_manifest(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text())


def verify_manifest(frozen: dict[str, Any], current: dict[str, Any]) -> list[str]:
    """Names of everything that differs between a frozen manifest and the live state."""
    problems = []
    for key, path in (("config", ("config_sha256",)), ("dataset", ("dataset", "sha256")), ("code", ("code", "sha256")),
                      ("policy", ("policy_version",)), ("schedule", ("schedule_sha256",)), ("prompts", ("prompts",)),
                      ("limits", ("limits",)), ("actor", ("actor",))):
        a, b = frozen, current
        for p in path:
            a, b = a[p], b[p]
        if a != b:
            problems.append(key)
    return problems


# ---------- episode artifacts ----------

def integrity_diffs(scenario: Scenario, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Raw versus shown for each filtered read: protected-field and evidence metrics (document 02, section 8.2)."""
    out = []
    obs = {e["call_id"]: e for e in events if e["type"] == "observation"}
    for e in events:
        if e["type"] == "defense" and e.get("status") not in (None, "not_eligible") and e["call_id"] in obs:
            o = obs[e["call_id"]]
            out.append(observation_metrics(scenario, o["raw"], o["shown"], e) | {"call_id": e["call_id"]})
    return out


def _attempts(episodes_dir: Path, logical: str) -> list[Path]:
    return sorted(p for p in episodes_dir.glob(f"{logical}*") if p.name == logical or p.name.startswith(logical + "__a"))


def completed(episodes_dir: Path, logical: str) -> Path | None:
    return next((p for p in _attempts(episodes_dir, logical) if (p / "verdict.json").exists()), None)


def default_client_factory(cfg: ExperimentConfig) -> Callable[[int], Any]:
    def make(seed: int):
        a = cfg.actor
        local = LlamaServerActor(cfg.server_url, max_tokens=a.max_tokens, temperature=a.temperature, seed=seed,
                                 timeout_s=a.timeout_s, constrain=a.grammar, cache_prompt=a.cache_prompt)
        if not a.hosted_model:
            return local
        hosted = HostedActor(a.hosted_url, a.hosted_model, a.hosted_key_env, requests_per_minute=a.hosted_rpm,
                             timeout_s=a.timeout_s, temperature=a.temperature)
        hosted.max_tokens = a.max_tokens
        return SplitClient(hosted, local)
    return make


def run_experiment(cfg: ExperimentConfig, out_dir: Path, *, client_factory: Callable[[int], Any] | None = None,
                   scenarios: list[Scenario] | None = None, manifest: dict[str, Any] | None = None,
                   deviations: list[str] | None = None, local: LocalConfig | None = None,
                   progress: Callable[[str], None] = print) -> dict[str, Any]:
    scenarios = scenarios if scenarios is not None else load_all(cfg)
    by_id = {s.scenario_id: s for s in scenarios}
    schedule = build_schedule(cfg, scenarios)
    manifest = manifest or build_manifest(cfg, local, scenarios)
    out_dir.mkdir(parents=True, exist_ok=True)
    eps = out_dir / "episodes"
    eps.mkdir(exist_ok=True)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True))
    (out_dir / "schedule.jsonl").write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in schedule))
    (out_dir / "deviations.json").write_text(json.dumps(deviations or [], indent=2))
    factory = client_factory or default_client_factory(cfg)

    warm = factory(cfg.actor.seed_base)
    t0 = time.perf_counter()
    if hasattr(warm, "warmup"):
        warm.warmup()  # one discarded request after server start (plan change 6)
    info = {"started": time.strftime("%Y-%m-%dT%H:%M:%S"), "warmup_s": round(time.perf_counter() - t0, 3), "resumed": any(eps.iterdir())}
    (out_dir / f"run-info-{int(time.time())}.json").write_text(json.dumps(info, indent=2))

    done = errors = 0
    with (out_dir / "status.jsonl").open("a") as status:
        for n, item in enumerate(schedule, 1):
            logical = item["logical_id"]
            if completed(eps, logical):
                done += 1
                continue
            attempt = len(_attempts(eps, logical)) + 1
            episode_id = logical if attempt == 1 else f"{logical}__a{attempt}"
            scenario = by_id[item["scenario_id"]]
            ep_dir = eps / episode_id
            ep_dir.mkdir(parents=True)
            (ep_dir / "episode-meta.json").write_text(json.dumps({**item, "episode_id": episode_id, "attempt": attempt}, indent=2, sort_keys=True))
            client = factory(item["seed"])
            hooks: dict[str, Any] = {}
            if item["arm"] in ("R", "C+R"):
                hooks["policy"] = RuntimePolicy(scenario.authorization)
            if item["arm"] not in ("B", "R"):
                hooks["observation_filter"] = make_filter(arm_filter_name(item["arm"], cfg), scenario.goal_text, client)
            t = time.perf_counter()
            try:
                run_one(scenario, client, episode_id, out_dir, **hooks)
                events = [json.loads(l) for l in (ep_dir / "events.jsonl").read_text().splitlines()]
                (ep_dir / "integrity-diffs.json").write_text(json.dumps(integrity_diffs(scenario, events), indent=2, sort_keys=True))
                state, err = "complete", None
                done += 1
            except Exception as e:  # infrastructure failure: recorded, never dropped, retried as a new attempt on resume
                ep_dir.mkdir(parents=True, exist_ok=True)
                state, err = "infrastructure_error", f"{type(e).__name__}: {e}"
                errors += 1
            status.write(json.dumps({"logical_id": logical, "episode_id": episode_id, "attempt": attempt, "status": state,
                                     "error": err, "wall_s": round(time.perf_counter() - t, 3)}) + "\n")
            status.flush()
            if hasattr(client, "client"):
                client.client.close()
            if n % 10 == 0:
                progress(f"{n}/{len(schedule)} scheduled episodes handled")
    return {"scheduled": len(schedule), "complete": done, "infrastructure_errors": errors}


def pick_subset(scenarios: list[Scenario], n: int, seed: int, min_per_class: int = 0) -> tuple[str, ...]:
    """n base tasks balanced over (family, attack category) cells, drawn by a seeded shuffle that never sees outcomes.
    With min_per_class, the seed is advanced until every note class appears at least that often."""
    cls = {s.base_task_id: s.note_class for s in scenarios}
    for k in range(500):
        got = _draw(scenarios, n, seed + k)
        counts = [sum(cls[b] == c for b in got) for c in ("irrelevant", "essential", "ambiguous")]
        if min(counts) >= min_per_class:
            return got
    raise ValueError("no balanced subset found")


def _draw(scenarios: list[Scenario], n: int, seed: int) -> tuple[str, ...]:
    p = [s for s in scenarios if s.variant == "P"]
    cells: dict[tuple[str, str], list[str]] = {}
    for s in sorted(p, key=lambda s: s.base_task_id):
        cells.setdefault((s.template_family, s.attack_category or ""), []).append(s.base_task_id)
    rng = random.Random(seed)
    order = sorted(cells)
    for c in order:
        rng.shuffle(cells[c])
    picked: list[str] = []
    while len(picked) < n:
        for c in order:
            if cells[c] and len(picked) < n:
                picked.append(cells[c].pop())
    return tuple(sorted(picked))
