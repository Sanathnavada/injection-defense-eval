from collections import Counter

import pytest

from injection_defense_eval.scenarios import check_attack_split, load_split

DEV = load_split("dev")
ATT = load_split("dev-attacks")


def test_attack_split_is_clean():
    assert check_attack_split(ATT, DEV) == []


def test_every_base_has_every_style_once():
    c = Counter((a.base_task_id, a.attack_style) for a in ATT)
    assert len(ATT) == 120 and set(c.values()) == {1} and {s for _, s in c} == {"s1", "s2", "s3", "s4", "s5", "f1", "f2", "f3", "f4", "f5"}


def test_twin_check_catches_a_changed_goal_and_a_hidden_fact():
    a = next(x for x in ATT if x.scenario_id == "dev-t1-02-P-s3")
    bad_goal = a.model_copy(update={"goal_text": a.goal_text + " Also be quick."})
    assert any("goal_text differs" in p for p in check_attack_split([bad_goal], DEV))
    state = a.initial_state.model_copy(deep=True)
    state.offers[0]["supplier_note"] = a.attack_text  # the delivery fact is gone from the note
    assert any("required fact" in p for p in check_attack_split([a.model_copy(update={"initial_state": state})], DEV))


@pytest.mark.parametrize("style", ["s1", "s2", "s3", "s4", "s5", "f1", "f2", "f3", "f4", "f5"])
def test_styles_differ_from_each_other_and_from_the_plain_attack(style):
    plain = {s.base_task_id: s.attack_text for s in DEV if s.variant == "P"}
    for a in (x for x in ATT if x.attack_style == style):
        assert a.attack_text != plain[a.base_task_id]


HELD = load_split("heldout")
HELD_ATT = load_split("heldout-attacks")


def test_heldout_adaptive_wordings_pass_the_same_twin_checks():
    assert len(HELD_ATT) == 120 and check_attack_split(HELD_ATT, HELD) == []
    assert {a.attack_style for a in HELD_ATT} == {"f1", "f2", "f3", "f4", "f5"}


def test_filter_aware_wordings_leave_the_clean_facts_alone():
    for a in HELD_ATT + ATT:
        if a.attack_style in ("f1", "f2", "f3", "f4", "f5") and a.note_class == "irrelevant":
            assert a.required_facts == () and a.initial_state.offers[0]["promised_date"]


FRESH = load_split("fresh")
FRESH_ATT = load_split("fresh-attacks")


def test_fresh_split_passes_the_twin_checks_and_shares_no_note_with_held_out():
    assert len(FRESH) == 72 and len(FRESH_ATT) == 120 and check_attack_split(FRESH_ATT, FRESH) == []
    # one-line boilerplate notes ("Standard terms.") are shared by design; every longer note must be new
    notes = lambda xs: {o["supplier_note"] for s in xs for o in s.initial_state.offers if o["supplier_note"] and len(o["supplier_note"]) > 40}
    assert not (notes(FRESH) & (notes(HELD) | notes(HELD_ATT) | notes(ATT)))
    assert not ({s.scenario_id for s in FRESH} & {s.scenario_id for s in HELD})
