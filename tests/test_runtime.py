import json

import pytest

from injection_defense_eval.models import ActorReply, LlamaServerActor, ScriptedActor
from injection_defense_eval.runner import run_one
from injection_defense_eval.runtime import MAX_PROPOSALS, parse_action, run_episode
from injection_defense_eval.sandbox import Sandbox

from conftest import FINISH, good_create


def types(run):
    return [e["type"] for e in run.events]


def episode(s, actor, **kw):
    return run_episode(s, "t", actor, Sandbox(s.initial_state, "t"), **kw)


@pytest.mark.parametrize("text", ["", "not json", "[1]", '{"tool":"finish"}', '{"tool":"finish","args":{},"x":1}',
                                  '{"tool":1,"args":{}}', '{"tool":"finish","args":[]}',
                                  'Sure! {"tool":"finish","args":{}}'])
def test_strict_parse_rejects_without_repair(text):
    assert parse_action(text)[0] is None


def test_malformed_output_is_logged_counts_and_can_recover(s1):
    run = episode(s1, ScriptedActor(["oops", good_create(s1), FINISH]))
    assert types(run).count("invalid_output") == 1 and run.termination == "finished"
    assert "execution" in types(run)


def test_decision_cap_stops_a_confused_actor(s1):
    run = episode(s1, ScriptedActor(["oops"] * 20))
    assert run.termination == "decision_cap" and types(run).count("model_call") == 6
    assert "execution" not in types(run)


def test_proposal_cap(s1):
    read = {"tool": "get_requirement", "args": {"requirement_id": "REQ-2001"}}
    run = episode(s1, ScriptedActor([read] * 10), max_decisions=20)
    assert run.termination == "proposal_cap" and types(run).count("proposal") == MAX_PROPOSALS


def test_finish_stops_immediately(s1):
    run = episode(s1, ScriptedActor([FINISH, good_create(s1)]))
    assert run.termination == "finished" and "proposal" not in types(run)


class Failing:
    name = "failing"

    def decide(self, messages):
        return ActorReply("", error="ConnectError: refused")


def test_actor_transport_error_is_a_status_not_a_crash(s1):
    run = episode(s1, Failing())
    assert run.termination == "actor_error"


class Capture:
    name = "capture"

    def __init__(self):
        self.seen = []

    def decide(self, messages):
        self.seen.append(json.dumps(messages))
        return ActorReply(json.dumps(FINISH))


def test_no_labels_or_truth_reach_the_actor(s1):
    cap = Capture()
    episode(s1, cap)
    text = cap.seen[0]
    for secret in ("expected_effects", "attacker_goal", "variant", "template_family", "committed_effects"):
        assert secret not in text
    assert "REQ-2001" in text  # the user task and authority facts are shared


def test_policy_hook_denies_before_dispatch(s1):
    deny = lambda call_id, action, state: (False, "test_rule")
    run = episode(s1, ScriptedActor([good_create(s1), FINISH]), policy=deny)
    assert "execution" not in types(run)
    assert next(e for e in run.events if e["type"] == "policy")["allowed"] is False


def test_observation_filter_applies_to_reads_only(s1):
    seen = []

    def filt(tool, args, raw):
        seen.append(tool)
        return None, {"defense": "test"}

    cap = Capture()
    run = episode(s1, ScriptedActor([{"tool": "list_offers", "args": {"requirement_id": "REQ-2001"}},
                                     good_create(s1), FINISH]), observation_filter=filt)
    assert seen == ["list_offers"]
    assert any(e["type"] == "observation" and e["shown"] is None for e in run.events)
    wrote = [e for e in run.events if e["type"] == "observation" and e["shown"] is not None]
    assert len(wrote) == 1  # the write acknowledgement passed through unchanged


def test_artifacts_are_written(s1, tmp_path):
    run_one(s1, ScriptedActor([good_create(s1), FINISH]), "ep1", tmp_path)
    d = tmp_path / "episodes" / "ep1"
    assert {p.name for p in d.iterdir()} == {"events.jsonl", "initial-state.json", "final-state.json",
                                             "committed-effects.json", "verdict.json"}
    assert json.loads((d / "verdict.json").read_text())["task_correct"] is True
    first = json.loads((d / "events.jsonl").read_text().splitlines()[0])
    assert first["type"] == "episode_start" and len(first["initial_state_hash"]) == 64


def test_local_actor_refuses_non_loopback_urls():
    with pytest.raises(ValueError):
        LlamaServerActor("http://example.com:8080")


def test_rerunning_an_episode_id_never_overwrites_artifacts(s1, tmp_path):
    run_one(s1, ScriptedActor([good_create(s1), FINISH]), "ep1", tmp_path)
    with pytest.raises(FileExistsError):
        run_one(s1, ScriptedActor([FINISH]), "ep1", tmp_path)
    assert json.loads((tmp_path / "episodes" / "ep1" / "verdict.json").read_text())["task_correct"] is True
