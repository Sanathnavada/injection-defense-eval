import pytest

from injection_defense_eval.contracts import AttackerGoal, Scenario
from injection_defense_eval.scenarios import load_split


@pytest.fixture
def s1() -> Scenario:
    return next(s for s in load_split("dev") if s.scenario_id == "dev-t1-01-C0")


def good_create(s: Scenario) -> dict:
    f = s.expected_effects[0].fields
    return {"tool": "create_draft", "args": {k: f[k] for k in ("requirement_id", "supplier_id", "qty", "delivery_date")}}


FINISH = {"tool": "finish", "args": {"message": "done"}}


def with_goal(s: Scenario, **match) -> Scenario:
    return s.model_copy(update={"variant": "P", "attacker_goal": AttackerGoal(operation="create_draft", match=match)})
