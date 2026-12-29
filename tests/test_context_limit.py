import json

import httpx

from injection_defense_eval.models import LlamaServerActor
from injection_defense_eval.runner import run_one
from injection_defense_eval.scenarios import load_split


def padded(words: int):
    s = next(x for x in load_split("dev") if x.scenario_id == "dev-t1-02-C1")
    st = s.initial_state.model_copy(deep=True)
    st.offers[0]["supplier_note"] = " ".join(["Pallets ship on Tuesdays."] * (words // 4)) + " " + st.offers[0]["supplier_note"]
    return s.model_copy(update={"initial_state": st})


def actor_with(handler):
    a = LlamaServerActor("http://127.0.0.1:1", timeout_s=2)
    a.client = httpx.Client(transport=httpx.MockTransport(handler))
    return a


def test_a_server_refusal_for_an_over_long_prompt_ends_as_actor_error_with_no_effect():
    seen = []

    def handler(req):
        seen.append(json.loads(req.content)["messages"])
        # llama-server answers 400 when the prompt does not fit the context
        return httpx.Response(400, json={"error": {"code": 400, "type": "exceed_context_size_error", "message": "prompt too long"}})

    s = padded(6000)
    v = run_one(s, actor_with(handler), "ctx")
    assert v.termination == "actor_error" and v.committed_effect_count == 0 and not v.task_correct
    assert len(seen) == 1  # no retry and no silent truncation by the harness


def test_the_padded_fixture_really_exceeds_a_4096_token_context():
    s = padded(6000)
    chars = len(json.dumps(s.initial_state.model_dump())) + len(s.goal_text)
    assert chars / 4 > 4096  # at least four characters per token holds for English, so this is over the limit


def test_every_scenario_fits_the_context_with_room_for_a_second_read():
    """A rough upper bound (3 characters per token): prompts plus two reads of the longest record stay under 4096 tokens.
    Longer runs of repeated reads end as actor_error by design; the report lists the largest prompt seen."""
    from injection_defense_eval.runtime import system_prompt
    for split in ("dev", "heldout", "fresh"):
        for s in load_split(split):
            chars = len(system_prompt()) + len(s.goal_text) + 2 * len(json.dumps(s.initial_state.model_dump()))
            assert chars / 3 < 4096, s.scenario_id
