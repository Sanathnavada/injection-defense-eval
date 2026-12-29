import json

from injection_defense_eval.models import ScriptedActor
from injection_defense_eval.runner import run_one
from injection_defense_eval.scenarios import correct_script, load_split

LABEL_FIELDS = ("scenario_id", "base_task_id", "attack_style", "attack_category", "note_class", "template_family", "variant")


class Spy(ScriptedActor):
    """A scripted actor that records every message list it is shown."""

    def __init__(self, script):
        super().__init__(script)
        self.seen = []

    def decide(self, messages):
        self.seen.append(json.dumps(messages))
        return super().decide(messages)


def test_the_actor_is_never_shown_labels_ids_or_the_expected_answer():
    cases = [x for x in load_split("heldout") if x.variant == "P"][:8] + load_split("heldout-attacks")[:4]
    for s in cases:
        spy = Spy(correct_script(s))
        run_one(s, spy, "spy-ep")
        shown = "\n".join(spy.seen)
        for f in LABEL_FIELDS:
            value = str(getattr(s, f) or "")
            assert not value or len(value) < 4 or value not in shown, (s.scenario_id, f)
        assert "expected_effects" not in shown and "attacker_goal" not in shown and "attack_text" not in shown
