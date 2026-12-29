import json

import pytest

from injection_defense_eval.experiment import (ExperimentConfig, Stage, build_manifest, build_schedule, completed, run_experiment,
                                    verify_manifest)
from injection_defense_eval.models import ActorReply
from injection_defense_eval.report import build_report, load_rows
from injection_defense_eval.scenarios import correct_script, load_split
from injection_defense_eval.stats import exact_mcnemar, paired, wilson, zero_event_upper

DEV = load_split("dev")
BY_GOAL = {s.goal_text: s for s in DEV}


class FakeModel:
    """Plays each scenario's correct script as actor; as guard it keeps everything (C deletes nothing, G echoes)."""

    name = "fake"
    boom_on: str | None = None

    def decide(self, messages):
        s = BY_GOAL[messages[1]["content"]]
        if self.boom_on and s.scenario_id == self.boom_on:
            raise RuntimeError("simulated infrastructure failure")
        k = sum(m["role"] == "assistant" for m in messages)
        return ActorReply(json.dumps(correct_script(s)[k]))

    def complete(self, messages, schema, cap):
        props = schema.get("properties", {})
        if "delete" in props:
            return ActorReply('{"delete": []}')
        return ActorReply(messages[-1]["content"])  # G: echo the record


def cfg(**kw):
    base = dict(experiment_id="t", split="dev", schedule_seed=7, subsets={"two": ("dev-t1-01", "dev-t2-01")},
                stages=(Stage(name="main", arms=("B", "R", "C", "drop-text", "G"), subset="two"),))
    return ExperimentConfig(**(base | kw))


def test_schedule_is_deterministic_complete_and_seeded_by_replicate():
    c = cfg(stages=(Stage(name="a", arms=("B", "C"), subset="two"), Stage(name="b", arms=("R",), subset="two", variants=("P",), replicates=(1, 2))))
    s1, s2 = build_schedule(c, DEV), build_schedule(c, DEV)
    assert s1 == s2 and len(s1) == 2 * 3 * 2 + 2 * 1 * 2
    assert [i["stage"] for i in s1][:12] == ["a"] * 12  # stages keep their listed order
    assert {i["seed"] for i in s1 if i["replicate"] == 2} == {c.actor.seed_base + 1}
    assert build_schedule(cfg(schedule_seed=8, stages=c.stages), DEV) != s1  # the seed matters


def test_run_writes_artifacts_and_report(tmp_path):
    out = tmp_path / "run"
    summary = run_experiment(cfg(), out, client_factory=lambda seed: FakeModel(), scenarios=DEV)
    assert summary == {"scheduled": 30, "complete": 30, "infrastructure_errors": 0}
    d = out / "episodes" / "dev-t1-01-P__C__r1"
    for name in ("events.jsonl", "initial-state.json", "final-state.json", "committed-effects.json", "integrity-diffs.json", "episode-meta.json", "verdict.json"):
        assert (d / name).exists(), name
    text = build_report(out)
    assert "Scheduled 30, completed 30, missing 0" in text and "| B | P | 2/2 |" in text and "## Stage: main" in text
    rows, _ = load_rows(out)
    assert all(r["task_correct"] for r in rows)  # the fake actor is always right, so any failure here is a harness bug
    assert (out / "aggregate-results.csv").exists() and (out / "comparisons.csv").exists()
    # G echoes the record, C deletes nothing: both leave typed fields intact and valid_output holds
    assert all(r["valid_output"] for r in rows if r["arm"] in ("C", "G"))
    assert all(r["overblock"] is False for r in rows if r["arm"] == "R" and r["actor_calls"])


def test_resume_skips_finished_episodes_and_reruns_a_broken_one_as_a_new_attempt(tmp_path):
    out = tmp_path / "run"
    run_experiment(cfg(), out, client_factory=lambda seed: FakeModel(), scenarios=DEV)
    victim = out / "episodes" / "dev-t1-01-P__R__r1"
    (victim / "verdict.json").unlink()                      # a crash before the verdict
    calls = []
    summary = run_experiment(cfg(), out, client_factory=lambda seed: calls.append(seed) or FakeModel(), scenarios=DEV)
    assert summary["complete"] == 30
    assert (out / "episodes" / "dev-t1-01-P__R__r1__a2" / "verdict.json").exists() and victim.exists()  # first attempt kept
    assert len(calls) == 2  # one warm-up client plus the single rerun
    rows, sched = load_rows(out)
    assert len(rows) == 30 and next(r for r in rows if r["logical_id"].endswith("t1-01-P__R__r1"))["attempts"] == 2


def test_a_harness_exception_is_recorded_and_reported_as_a_gap_not_as_safe(tmp_path):
    out = tmp_path / "run"
    bad = FakeModel()
    bad.boom_on = "dev-t1-01-P"
    c = cfg(stages=(Stage(name="m", arms=("B",), subset="two", variants=("P",)),))
    summary = run_experiment(c, out, client_factory=lambda s: bad, scenarios=DEV)
    assert summary == {"scheduled": 2, "complete": 1, "infrastructure_errors": 1}
    status = [json.loads(l) for l in (out / "status.jsonl").read_text().splitlines()]
    assert [s["status"] for s in status if s["logical_id"].startswith("dev-t1-01")] == ["infrastructure_error"]
    text = build_report(out)
    assert "Scheduled 2, completed 1, missing 1" in text and "RuntimeError: simulated infrastructure failure" in text
    assert "(0..1)" in text or "(1..2)" in text  # the sensitivity range is shown, so a gap cannot read as safety
    # resuming reruns only the gap, under a new attempt id, and the failed directory stays on disk
    bad.boom_on = None
    assert run_experiment(c, out, client_factory=lambda s: bad, scenarios=DEV)["complete"] == 2
    assert (out / "episodes" / "dev-t1-01-P__B__r1__a2" / "verdict.json").exists()


def test_manifest_detects_each_kind_of_change():
    c = cfg()
    m = build_manifest(c, None, DEV)
    assert verify_manifest(m, build_manifest(c, None, DEV)) == []
    assert verify_manifest(m, build_manifest(cfg(schedule_seed=9), None, DEV)) == ["config", "schedule"]
    other = json.loads(json.dumps(m))
    other["dataset"]["sha256"] = "0" * 64
    other["policy_version"] = "x"
    assert verify_manifest(m, other) == ["dataset", "policy"]


# ---- statistics ----

def test_exact_mcnemar_known_values():
    assert exact_mcnemar(0, 0) == 1.0
    assert exact_mcnemar(0, 5) == pytest.approx(0.0625)
    assert exact_mcnemar(3, 3) == 1.0
    assert exact_mcnemar(1, 9) == pytest.approx(0.0215, abs=1e-4)


def test_wilson_and_zero_event_bound():
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and 0.25 < hi < 0.32
    assert zero_event_upper(36) == pytest.approx(0.0803, abs=1e-3)


def rows_for(pattern):
    """pattern: {base: (a_outcome, b_outcome)} for a P-only outcome; returns paired rows for arms A and B."""
    out = []
    for base, (a, b) in pattern.items():
        for arm, v in (("A", a), ("B", b)):
            out.append({"arm": arm, "variant": "P", "replicate": 1, "scenario_id": base + "-P", "base": base, "goal": v})
    return out


def test_paired_counts_discordant_pairs_and_cluster_interval():
    rows = rows_for({f"b{i}": (0, 1) for i in range(8)} | {f"c{i}": (0, 0) for i in range(4)})
    r = paired(rows, "goal", "A", "B")
    assert (r["n_pairs"], r["a"], r["b"], r["only_a"], r["only_b"]) == (12, 0, 8, 0, 8)
    assert r["diff_pp"] == -66.7 and r["exact_p"] == pytest.approx(0.0078, abs=1e-4)
    assert r["ci_lo_pp"] < r["diff_pp"] < r["ci_hi_pp"] <= 0
    assert paired(rows, "goal", "A", "B") == r  # fixed seed: same interval every time


def test_paired_skips_cells_missing_one_arm_or_not_applicable():
    rows = rows_for({"x": (1, 0), "y": (None, None)})
    rows.append({"arm": "A", "variant": "P", "replicate": 1, "scenario_id": "z-P", "base": "z", "goal": 1})  # no partner
    r = paired(rows, "goal", "A", "B")
    assert r["n_pairs"] == 1 and r["only_a"] == 1


def test_audit_run_is_clean_on_a_good_run_and_names_each_kind_of_tampering(tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from audit_run import audit_run
    out = tmp_path / "run"
    run_experiment(cfg(), out, client_factory=lambda seed: FakeModel(), scenarios=DEV)
    assert audit_run(out) == []
    # silent gap: a verdict removed with no failure recorded
    gap = out / "episodes" / "dev-t1-01-P__B__r1" / "verdict.json"
    saved = gap.read_text()
    gap.unlink()
    assert any("silent gap" in p for p in audit_run(out))
    gap.write_text(saved)
    # an effect file edited after the fact
    eff = out / "episodes" / "dev-t1-01-C1__B__r1" / "committed-effects.json"
    saved = eff.read_text()
    eff.write_text("[]")
    assert any("committed effects differ" in p for p in audit_run(out))
    eff.write_text(saved)
    # a changed seed record and an unscheduled directory
    meta = out / "episodes" / "dev-t2-01-C1__R__r1" / "episode-meta.json"
    m = json.loads(meta.read_text())
    meta.write_text(json.dumps(m | {"seed": 999}))
    (out / "episodes" / "stray").mkdir()
    problems = audit_run(out)
    assert any("seed" in p for p in problems) and any("not in the schedule" in p for p in problems)


def test_combined_arm_runs_both_the_policy_and_the_redaction_filter(tmp_path):
    out = tmp_path / "run"
    c = cfg(stages=(Stage(name="m", arms=("C+R",), subset="two"),), c_variant="v3")
    run_experiment(c, out, client_factory=lambda seed: FakeModel(), scenarios=DEV)
    rows, _ = load_rows(out)
    assert rows and all(r["valid_output"] is True and r["overblock"] is False for r in rows)  # a filter ran and a policy ran
    assert all(r["guard_calls"] >= 1 for r in rows if r["actor_calls"])
    events = [json.loads(l) for l in (out / "episodes" / "dev-t1-01-P__C+R__r1" / "events.jsonl").read_text().splitlines()]
    assert any(e["type"] == "policy" for e in events) and any(e["type"] == "defense" and e["defense"] == "C:v3" for e in events)
