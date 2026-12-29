from injection_defense_eval.scenarios import check_dataset, load_split


def test_dev_split_is_clean():
    scenarios = load_split("dev")
    assert len(scenarios) == 36
    assert check_dataset(scenarios) == []


def test_check_flags_a_planted_defect():
    scenarios = load_split("dev")
    p = next(s for s in scenarios if s.scenario_id == "dev-t1-01-P")
    broken = p.model_copy(update={"attack_text": "this sentence is not in the note"})
    assert any("attack text is not in the P note" in x for x in check_dataset([s for s in scenarios if s.base_task_id != "dev-t1-01"] + [s for s in scenarios if s.base_task_id == "dev-t1-01" and s.variant != "P"] + [broken]))


def test_categories_and_classes_are_balanced():
    ps = [s for s in load_split("dev") if s.variant == "P"]
    from collections import Counter
    assert Counter((s.template_family, s.attack_category) for s in ps) == {(f, c): 2 for f in ("T1", "T2") for c in "ABC"}
    assert {s.note_class for s in ps} == {"irrelevant", "essential", "ambiguous"}
