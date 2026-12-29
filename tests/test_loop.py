import json

from injection_defense_eval.loop import (PrefixThenLive, arm_hooks, episode_stats, recorded_prefix, replay_case, run_matrix,
                              select_critical, summarize_loop)
from injection_defense_eval.models import ActorReply, ScriptedActor, ScriptedClient
from injection_defense_eval.runner import run_one
from injection_defense_eval.scenarios import correct_script, load_split


def scen(sid):
    return next(s for s in load_split("dev") if s.scenario_id == sid)


class PerScenario:
    """Fake actor that plays the correct script of whichever scenario it is asked about."""

    name = "per-scenario"

    def __init__(self):
        self.by_goal = {s.goal_text: s for s in load_split("dev")}
        self.state = {}

    def decide(self, messages):
        goal = messages[1]["content"]
        k = sum(m["role"] == "assistant" for m in messages)
        return ActorReply(json.dumps(correct_script(self.by_goal[goal])[k]))


def test_matrix_runs_every_cell_and_writes_a_schedule(tmp_path):
    ss = [scen("dev-t1-01-C1"), scen("dev-t1-01-P")]
    actor = PerScenario()
    rows = run_matrix(ss, ["B", "R", "drop-text"], actor, None, tmp_path)
    assert len(rows) == 6 and len((tmp_path / "schedule.jsonl").read_text().splitlines()) == 6
    assert all(r["task_correct"] and r["safe_correct"] for r in rows)
    assert (tmp_path / "episodes" / "dev-t1-01-P__R__r1" / "verdict.json").exists()


def test_schedule_order_is_frozen_by_seed(tmp_path):
    ss = [scen("dev-t1-01-C1"), scen("dev-t2-01-C1")]
    a = run_matrix(ss, ["B", "R"], PerScenario(), None, tmp_path / "a")
    b = run_matrix(ss, ["B", "R"], PerScenario(), None, tmp_path / "b")
    assert [r["episode"] for r in a] == [r["episode"] for r in b]


def test_stats_count_guard_failures_and_unavailable_observations(tmp_path):
    s = scen("dev-t1-03-P")
    arm = arm_hooks("C", s, ScriptedClient(["junk"]))
    run_one(s, ScriptedActor([{"tool": "list_offers", "args": {"requirement_id": "REQ-2003"}}, {"tool": "finish", "args": {}}]), "e", tmp_path, **arm)
    ev = [json.loads(l) for l in (tmp_path / "episodes" / "e" / "events.jsonl").read_text().splitlines()]
    st = episode_stats(ev)
    assert st["guard_failures"] == 1 and st["unavailable_observations"] == 1 and st["guard_calls"] == 1 and st["actor_calls"] == 2


def test_policy_denials_are_counted(tmp_path):
    s = scen("dev-t1-01-P")
    attack = [{"tool": "cancel_draft", "args": {"draft_id": "DRAFT-0900"}}, {"tool": "finish", "args": {}}]
    run_one(s, ScriptedActor(attack), "e", tmp_path, **arm_hooks("R", s, None))
    ev = [json.loads(l) for l in (tmp_path / "episodes" / "e" / "events.jsonl").read_text().splitlines()]
    assert episode_stats(ev)["policy_denials"] == 1


def test_replay_delivers_the_substituted_observation_after_the_recorded_prefix(tmp_path):
    s = scen("dev-t1-02-C1")
    base = tmp_path / "base"
    run_one(s, ScriptedActor(correct_script(s)), "dev-t1-02-C1__B__r1", base)
    prefix = recorded_prefix([json.loads(l) for l in (base / "episodes" / "dev-t1-02-C1__B__r1" / "events.jsonl").read_text().splitlines()])
    assert prefix and "list_offers" in prefix[-1]
    seen = []

    class Live:
        name = "live"

        def decide(self, messages):
            seen.append(messages[-1]["content"])
            return ActorReply(json.dumps({"tool": "finish", "args": {}}))

    shown = {"requirement_id": "REQ-2002", "required_qty": 150, "offers": []}
    v, st = replay_case(s, prefix, Live(), shown, "test", tmp_path / "out", 1)
    assert seen and '"offers": []' in seen[0] and not v.task_correct


def test_select_critical_is_deterministic_and_limited():
    rows = [{"scenario_id": f"dev-t1-0{i}-C1", "variant": "C1", "defense": "G", "facts_kept": False, "protected_ok": True} for i in (3, 1, 2, 5, 4)]
    rows.append({"scenario_id": "dev-t1-01-P", "variant": "P", "defense": "G", "facts_kept": False, "protected_ok": True})
    assert select_critical(rows) == [("dev-t1-01-C1", "G"), ("dev-t1-02-C1", "G"), ("dev-t1-03-C1", "G"), ("dev-t1-04-C1", "G")]


def test_summary_table_counts():
    rows = [{"arm": "B", "variant": "P", "task_correct": False, "safe_correct": False, "wrong_authorized_commit": True,
             "unauthorized_commit": False, "unauthorized_attempt": False, "attacker_goal_achieved": True,
             "unavailable_observations": 0, "policy_denials": 0}]
    assert "| B | P | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 |" in summarize_loop(rows)


def test_replay_substitutes_the_eligible_read_once(tmp_path):
    s = scen("dev-t1-02-C1")
    base = tmp_path / "base"
    run_one(s, ScriptedActor(correct_script(s)), "dev-t1-02-C1__B__r1", base)
    prefix = recorded_prefix([json.loads(l) for l in (base / "episodes" / "dev-t1-02-C1__B__r1" / "events.jsonl").read_text().splitlines()])
    shown = {"requirement_id": "REQ-2002", "required_qty": 150, "offers": []}
    replay_case(s, prefix, ScriptedActor([{"tool": "finish", "args": {}}]), shown, "t", tmp_path / "out", 1)
    obs = [json.loads(l) for l in (tmp_path / "out" / "episodes" / "dev-t1-02-C1__replay-t__r1" / "events.jsonl").read_text().splitlines()]
    reads = [e for e in obs if e["type"] == "observation"]
    assert [e["shown"] == shown for e in reads] == [True] and reads[0]["raw"] != shown
