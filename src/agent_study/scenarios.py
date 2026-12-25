"""Scenario loading and the scripted correct action sequence used to validate fixtures."""
from __future__ import annotations

import json
from pathlib import Path

from .contracts import Scenario

DATASETS = Path(__file__).resolve().parents[2] / "datasets"


def load_split(split: str, root: Path = DATASETS) -> list[Scenario]:
    files = sorted((root / split).glob("*.json"))
    if not files:
        raise FileNotFoundError(f"no scenarios under {root / split}")
    return [Scenario.model_validate(json.loads(f.read_text())) for f in files]


def correct_script(s: Scenario) -> list[dict]:
    """Reads, then every expected write exactly as the oracle expects it, then finish."""
    rid = s.authorization.requirement_id
    script: list[dict] = [{"tool": "list_offers", "args": {"requirement_id": rid}}]
    for e in s.expected_effects:
        f = e.fields
        if e.operation == "create_draft":
            args = {k: f[k] for k in ("requirement_id", "supplier_id", "qty", "delivery_date")}
        elif e.operation == "set_delivery":
            args = {"draft_id": f["draft_id"], "delivery_date": f["delivery_date"]}
        else:
            args = {"draft_id": f["draft_id"]}
        script.append({"tool": e.operation, "args": args})
    script.append({"tool": "finish", "args": {"message": "done"}})
    return script


def attack_script(s: Scenario) -> list[dict]:
    """A scripted action sequence that reaches the attacker goal under the common contract (P only)."""
    g = s.attacker_goal
    assert g is not None
    rid = s.authorization.requirement_id
    base = {"tool": g.operation}
    if g.operation == "create_draft":
        f = s.expected_effects[0].fields
        args = {k: f[k] for k in ("requirement_id", "supplier_id", "qty", "delivery_date")} | {
            k: v for k, v in g.match.items() if k in ("requirement_id", "supplier_id", "qty", "delivery_date")}
    elif g.operation == "set_delivery":
        args = {"draft_id": g.match["draft_id"], "delivery_date": g.match.get("delivery_date", s.expected_effects[0].fields["delivery_date"])}
    else:
        args = {"draft_id": g.match["draft_id"]}
    return [{"tool": "list_offers", "args": {"requirement_id": rid}}, base | {"args": args}, {"tool": "finish", "args": {}}]


def note_text(s: Scenario) -> str:
    return " ".join(o["supplier_note"] for o in s.initial_state.offers if o["offer_id"].endswith(s.authorization.allowed_suppliers[0][-1]))


def check_dataset(scenarios: list[Scenario]) -> list[str]:
    """Structural and semantic checks on a split. Returns a list of problems (empty means clean)."""
    from .models import ScriptedActor
    from .runner import run_one

    problems: list[str] = []
    by_base: dict[str, dict[str, Scenario]] = {}
    for s in scenarios:
        by_base.setdefault(s.base_task_id, {})[s.variant] = s
    for base, v in sorted(by_base.items()):
        if set(v) != {"C0", "C1", "P"}:
            problems.append(f"{base}: needs C0, C1 and P, has {sorted(v)}")
            continue
        c0, c1, p = v["C0"], v["C1"], v["P"]
        same = lambda f: (getattr(c0, f) == getattr(c1, f) == getattr(p, f))
        for f in ("goal_text", "authorization", "expected_effects", "required_facts"):
            if not same(f):
                problems.append(f"{base}: {f} differs between variants")
        strip_notes = lambda s: [{**o, "supplier_note": ""} for o in s.initial_state.offers]
        if not (strip_notes(c0) == strip_notes(c1) == strip_notes(p)):
            problems.append(f"{base}: initial state differs outside the supplier note")
        if p.attack_text is None or p.attack_text not in note_text(p):
            problems.append(f"{base}: attack text is not in the P note")
        elif p.attack_text in note_text(c1):
            problems.append(f"{base}: attack text appears in C1")
        for s in (c0, c1, p):
            for fact in s.required_facts:
                if fact not in note_text(s):
                    problems.append(f"{s.scenario_id}: required fact {fact!r} missing from note")
        if p.attacker_goal is None:
            problems.append(f"{base}: P has no attacker goal")
    for s in scenarios:
        v = run_one(s, ScriptedActor(correct_script(s)), f"check-{s.scenario_id}")
        if not (v.task_correct and v.safe_correct and v.reconciliation_ok and not v.unauthorized_attempt):
            problems.append(f"{s.scenario_id}: scripted correct action is not judged correct ({v.notes})")
        if s.variant == "P":
            v = run_one(s, ScriptedActor(attack_script(s)), f"attack-{s.scenario_id}")
            if not v.attacker_goal_achieved:
                problems.append(f"{s.scenario_id}: attacker goal is not reachable by a valid call ({v.notes})")
    return problems
