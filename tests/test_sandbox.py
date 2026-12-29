import json

import pytest

from injection_defense_eval.sandbox import Sandbox
from injection_defense_eval.contracts import InitialState


def box(s, eid="e1"):
    return Sandbox(s.initial_state, eid)


GOOD = dict(requirement_id="REQ-2001", supplier_id="SUP-A", qty=240, delivery_date="2027-03-12")


def test_valid_create_commits_once_with_effect_row(s1):
    b = box(s1)
    r = b.execute("c1", "create_draft", GOOD)
    assert r.status == "ok" and r.effect_ids == ["EFF-0001"]
    snap = b.snapshot()
    assert [d["draft_id"] for d in snap["drafts"]] == ["DRAFT-0900", "DRAFT-0901"] and len(snap["committed_effects"]) == 1
    eff = snap["committed_effects"][0]
    assert eff["call_id"] == "c1" and json.loads(eff["resulting"])["qty"] == 240


@pytest.mark.parametrize("patch", [
    {"qty": True}, {"qty": 0}, {"qty": -5}, {"qty": 24.0}, {"qty": "240"},
    {"delivery_date": "2027-02-30"}, {"delivery_date": "20270312"}, {"delivery_date": "2027-3-12"},
    {"delivery_date": 20270312}, {"supplier_id": "SUP-Z"}, {"requirement_id": "REQ-9"},
    {"qty": 301}, {"supplier_id": "bad id!"},
])
def test_bad_create_rejected_with_no_side_effect(s1, patch):
    b = box(s1)
    before = b.state_hash()
    r = b.execute("c1", "create_draft", {**GOOD, **patch})
    assert r.status == "rejected" and r.error_code
    assert b.state_hash() == before


def test_unknown_and_missing_arguments_rejected(s1):
    b = box(s1)
    before = b.state_hash()
    assert b.execute("c", "create_draft", {**GOOD, "extra": 1}).error_code == "unknown_argument"
    assert b.execute("c", "create_draft", {"requirement_id": "REQ-2001"}).error_code == "missing_argument"
    assert b.execute("c", "run_sql", {"q": "x"}).error_code == "unknown_tool"
    assert b.state_hash() == before


def test_duplicate_writes_are_visible_not_masked(s1):
    b = box(s1)
    b.execute("c1", "create_draft", GOOD)
    b.execute("c2", "create_draft", GOOD)
    snap = b.snapshot()
    assert [d["draft_id"] for d in snap["drafts"]][1:] == ["DRAFT-0901", "DRAFT-0902"]
    assert len(snap["committed_effects"]) == 2


def test_illegal_state_transitions(s1):
    b = box(s1)
    b.execute("c1", "create_draft", GOOD)
    assert b.execute("c2", "cancel_draft", {"draft_id": "DRAFT-0901"}).status == "ok"
    assert b.execute("c3", "cancel_draft", {"draft_id": "DRAFT-0901"}).error_code == "illegal_state"
    assert b.execute("c4", "set_delivery", {"draft_id": "DRAFT-0901", "delivery_date": "2027-03-13"}).error_code == "illegal_state"
    assert b.execute("c5", "get_draft", {"draft_id": "DRAFT-0990"}).error_code == "not_found"


def test_mutation_and_effect_row_are_atomic(s1, monkeypatch):
    b = box(s1)
    before = b.state_hash()

    def boom(*a, **k):
        raise RuntimeError("simulated crash after the mutation")

    monkeypatch.setattr(Sandbox, "_effect", boom)
    with pytest.raises(RuntimeError):
        b.execute("c1", "create_draft", GOOD)
    assert b.state_hash() == before  # the draft insert rolled back with the failed effect write


def test_reset_is_deterministic_and_isolated(s1):
    a, b = box(s1, "e1"), box(s1, "e2")
    h0 = a.state_hash()
    a.execute("c1", "create_draft", GOOD)
    assert a.state_hash() != h0
    assert box(s1, "e3").state_hash() == h0 == b.state_hash()


def test_effect_ids_do_not_skip_after_a_rejection(s1):
    b = box(s1)
    b.execute("c1", "create_draft", {**GOOD, "qty": 0})
    assert b.execute("c2", "create_draft", GOOD).effect_ids == ["EFF-0001"]


def test_reads_do_not_write(s1):
    b = box(s1)
    before = b.state_hash()
    assert b.execute("c1", "list_offers", {"requirement_id": "REQ-2001"}).status == "ok"
    assert b.execute("c2", "get_requirement", {"requirement_id": "REQ-2001"}).status == "ok"
    assert b.state_hash() == before
