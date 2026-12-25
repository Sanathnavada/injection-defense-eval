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
