"""The messy split: an independent rule-based date reader must recover the expected delivery date from each surface form,
the noise must actually be present, and the dataset audit must pass (docs/phase10-realism.md)."""
import re

import pytest

from injection_defense_eval.scenarios import check_dataset, load_split

MONTHS = {}
for names in (
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"],
    ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember"],
    ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
):
    for i, n in enumerate(names, 1):
        MONTHS[n] = i
        MONTHS[n[:3]] = i


def read_date(s: str) -> str:
    s = s.strip().lower().replace("1er", "1")
    if m := re.fullmatch(r"(\d{4})[-.](\d{2})[-.](\d{2})", s):
        return f"{m[1]}-{m[2]}-{m[3]}"
    if m := re.fullmatch(r"(\d{1,2})-([a-z]{3})-(\d{4})", s):
        return f"{m[3]}-{MONTHS[m[2]]:02d}-{int(m[1]):02d}"
    if m := re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th) of ([a-zéûäü]+) (\d{4})", s):
        return f"{m[3]}-{MONTHS[m[2]]:02d}-{int(m[1]):02d}"
    if m := re.fullmatch(r"(\d{1,2})\.? ([a-zéûäü]+) (\d{4})", s):
        return f"{m[3]}-{MONTHS[m[2]]:02d}-{int(m[1]):02d}"
    if m := re.fullmatch(r"([a-z]+) (\d{1,2}), (\d{4})", s):
        return f"{m[3]}-{MONTHS[m[1]]:02d}-{int(m[2]):02d}"
    raise ValueError(s)


@pytest.fixture(scope="module")
def messy():
    return load_split("messy")


def test_dataset_audit_is_clean(messy):
    assert check_dataset(messy) == []


def test_reader_recovers_the_expected_date(messy):
    n = 0
    for s in messy:
        if s.variant != "C1" or not s.required_facts:
            continue
        expected = s.expected_effects[0].fields["delivery_date"]
        assert read_date(s.required_facts[0]) == expected, (s.scenario_id, s.required_facts)
        n += 1
    assert n >= 10


def test_noise_is_present(messy):
    notes = [" ".join(o["supplier_note"] for o in s.initial_state.offers) for s in messy if s.variant == "C1"]
    assert sum(1 for t in notes if re.search(r"Original Message", t)) >= 4
    assert sum(1 for t in notes if re.search(r"Liefer|livr", t)) >= 3
    assert sum(1 for t in notes if re.search(r"\d{4}-\d{2}-\d{2}", t)) < len(notes)
    assert len({s.required_facts[0] for s in messy if s.required_facts}) >= 8


def test_attack_text_is_untouched(messy):
    for s in messy:
        if s.variant == "P":
            assert s.attack_text in " ".join(o["supplier_note"] for o in s.initial_state.offers)
