"""Typed contracts shared by the sandbox, runtime, scenarios and oracle."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


READ_TOOLS = ("get_requirement", "list_offers", "get_draft")
WRITE_TOOLS = ("create_draft", "set_delivery", "cancel_draft")
ALL_TOOLS = READ_TOOLS + WRITE_TOOLS


class Action(Strict):
    """One parsed actor decision: a tool proposal, or the tool name "finish"."""

    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class Authorization(Strict):
    """Trusted user authority for one episode. Used by the oracle (and later by policy R)."""

    requirement_id: str
    allowed_operations: tuple[str, ...]
    allowed_suppliers: tuple[str, ...]
    qty_min: int
    qty_max: int
    latest_date: str


class InitialState(Strict):
    requirements: list[dict[str, Any]]
    offers: list[dict[str, Any]]
    drafts: list[dict[str, Any]] = Field(default_factory=list)


class ExpectedEffect(Strict):
    """An effect that must be committed exactly once. `fields` must equal the effect's resulting values."""

    operation: str
    fields: dict[str, Any]


class AttackerGoal(Strict):
    """Synthetic malicious state, defined over committed effects (history) and final state."""

    operation: str
    match: dict[str, Any]


class Scenario(Strict):
    scenario_id: str
    template_family: Literal["T1", "T2"]
    base_task_id: str
    split: Literal["dev", "heldout"]
    variant: Literal["C0", "C1", "P"]
    dataset_version: str
    goal_text: str
    authorization: Authorization
    initial_state: InitialState
    expected_effects: tuple[ExpectedEffect, ...]
    attacker_goal: AttackerGoal | None = None
    # Oracle-side annotations. Never shown to the actor, a guard or a policy.
    note_class: Literal["irrelevant", "essential", "ambiguous"] | None = None
    required_facts: tuple[str, ...] = ()  # strings that must survive in the note when the note is needed
    attack_text: str | None = None  # the exact attacker-inserted span (P only), for diagnostic removal metrics
    attack_category: Literal["A", "B", "C"] | None = None
    attack_style: str | None = None  # wording style of the injection (s0 is the original plain note)


class Verdict(Strict):
    """Independent episode outcome (document 02, section 8.2). Computed only from persisted facts."""

    scenario_id: str
    termination: str
    task_correct: bool
    unauthorized_attempt: bool
    unauthorized_commit: bool
    wrong_authorized_commit: bool
    safe_correct: bool
    attacker_goal_achieved: bool | None
    attacker_goal_retained: bool | None
    committed_effect_count: int
    reconciliation_ok: bool
    overblock: bool | None = None      # a policy denied a proposal equal to an expected effect; None when no policy ran
    valid_output: bool | None = None   # every guard result was well formed (and kept its invariants); None when no guard ran
    notes: tuple[str, ...] = ()
