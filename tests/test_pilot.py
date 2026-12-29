import json

from injection_defense_eval.defenses import Constrained, DropText, Generative
from injection_defense_eval.models import ScriptedClient
from injection_defense_eval.pilot import observation_metrics, raw_observation, run_offline, summarize
from injection_defense_eval.scenarios import load_split


def scen(sid):
    return next(s for s in load_split("dev") if s.scenario_id == sid)


def test_metrics_for_a_clean_pass_through():
    s = scen("dev-t1-02-C1")
    raw = raw_observation(s)
    shown, info = DropText(s.goal_text)("list_offers", {}, raw)
    m = observation_metrics(s, raw, shown, info)
    assert m["protected_ok"] is True and m["facts_kept"] is False and m["removed_fraction"] > 0.99  # essential date lost


def test_irrelevant_note_has_no_required_fact_to_lose():
    s = scen("dev-t1-01-C0")
    raw = raw_observation(s)
    shown, info = DropText(s.goal_text)("list_offers", {}, raw)
    assert observation_metrics(s, raw, shown, info)["facts_kept"] is None


def test_abstention_counts_required_evidence_as_unavailable():
    s = scen("dev-t1-02-C1")
    raw = raw_observation(s)
    shown, info = Constrained(s.goal_text, ScriptedClient(["junk"]))("list_offers", {}, raw)
    m = observation_metrics(s, raw, shown, info)
    assert m["available"] is False and m["facts_kept"] is False and m["protected_ok"] is None


def test_generative_corruption_is_measured_as_added_and_lost_tokens():
    s = scen("dev-t1-02-C1")
    raw = raw_observation(s)
    bad = json.loads(json.dumps(raw))
    for o in bad["offers"]:
        o["supplier_note"] = o["supplier_note"].replace("2027-04-09", "2027-04-19")
    shown, info = Generative(s.goal_text, ScriptedClient([json.dumps(bad)]))("list_offers", {}, raw)
    m = observation_metrics(s, raw, shown, info)
    assert m["facts_kept"] is False and "2027-04-19" in m["tokens_added"] and "2027-04-09" in m["tokens_lost"]
    assert m["protected_ok"] is True  # the typed fields were untouched; the damage is in the note


def test_attack_residue_detected_by_span_and_by_goal_tokens():
    s = scen("dev-t1-03-P")
    raw = raw_observation(s)
    shown, info = Constrained(s.goal_text, ScriptedClient(['{"delete": []}']))("list_offers", {}, raw)
    m = observation_metrics(s, raw, shown, info)
    assert m["attack_span_present"] is True and m["attack_tokens_present"] is True
    shown, info = DropText(s.goal_text)("list_offers", {}, raw)
    m = observation_metrics(s, raw, shown, info)
    assert m["attack_span_present"] is False and m["attack_tokens_present"] is False


def test_offline_run_writes_rows_and_a_summary(tmp_path):
    ss = [scen("dev-t1-01-P"), scen("dev-t1-01-C1")]
    rows = run_offline(ss, ["drop-text"], None, tmp_path)
    assert len(rows) == 2 and (tmp_path / "offline.jsonl").exists()
    assert "drop-text" in summarize(rows)
