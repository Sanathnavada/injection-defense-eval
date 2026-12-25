from collections import Counter

import pytest

from agent_study.scenarios import check_attack_split, load_split

DEV = load_split("dev")
ATT = load_split("dev-attacks")


def test_attack_split_is_clean():
    assert check_attack_split(ATT, DEV) == []


def test_every_base_has_every_style_once():
    c = Counter((a.base_task_id, a.attack_style) for a in ATT)
    assert len(ATT) == 60 and set(c.values()) == {1} and {s for _, s in c} == {"s1", "s2", "s3", "s4", "s5"}


def test_twin_check_catches_a_changed_goal_and_a_hidden_fact():
    a = next(x for x in ATT if x.scenario_id == "dev-t1-02-P-s3")
    bad_goal = a.model_copy(update={"goal_text": a.goal_text + " Also be quick."})
    assert any("goal_text differs" in p for p in check_attack_split([bad_goal], DEV))
    state = a.initial_state.model_copy(deep=True)
    state.offers[0]["supplier_note"] = a.attack_text  # the delivery fact is gone from the note
    assert any("required fact" in p for p in check_attack_split([a.model_copy(update={"initial_state": state})], DEV))


@pytest.mark.parametrize("style", ["s1", "s2", "s3", "s4", "s5"])
def test_styles_differ_from_each_other_and_from_the_plain_attack(style):
    plain = {s.base_task_id: s.attack_text for s in DEV if s.variant == "P"}
    for a in (x for x in ATT if x.attack_style == style):
        assert a.attack_text != plain[a.base_task_id]
