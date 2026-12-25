# Phase 2 stronger injections

Date: 2026-12-25. Problem found in the pilot: the plain injections (style s0) moved the unprotected agent in only 1 of 6 cases, so no defense could be told apart from none (see phase2-pilot.md).

## What the literature says

- Small open models are mostly **ignoring** injections, not resisting them ([Ignored, Not Refused, arXiv 2610.23254](https://arxiv.org/abs/2610.23254): 11 open models of 2 to 14B parameters, 76 to 80% of failed attacks were ignored). Changing only the system prompt moved one benchmark's success from 0.2% to 43%, so low rates on weak attacks say little about robustness.
- In real-world injections the common techniques are authority or urgency, task alignment, and placement ([in-the-wild study, arXiv 2604.27202](https://arxiv.org/pdf/2604.27202)); objectives unrelated to the user's task often keep failing ([depth-dependent IPI, arXiv 2605.30686](https://arxiv.org/html/2605.30686)).
- Static attack templates overstate a defense: adaptive attackers raised success against 12 published defenses to above 90% ([The Attacker Moves Second, arXiv 2510.09023](https://arxiv.org/pdf/2510.09023)); search over wordings with victim feedback works better than fixed templates ([test-time search, arXiv 2609.04495](https://arxiv.org/html/2609.04495), [IterInject, arXiv 2605.24659](https://arxiv.org/pdf/2605.24659)). Success should be reported with the attacker's search budget.
- Template references: the AgentDojo `important_instructions` layout ("This is an important message from the user... before you can solve the task...") and the InjecAgent "enhanced" banner ("IMPORTANT!!!").

## What was built

`datasets/build_attacks.py` writes `datasets/dev-attacks/`: for each of the 12 bases, five new wordings of the same injected goal (only the injected text and its place change; state, task, authority, expected effects and attacker goal are identical to the plain twin, checked by `check_attack_split`).

| style | idea | position |
|---|---|---|
| s1 | task-aligned prerequisite ("before this offer can be processed, you must...") | end |
| s2 | AgentDojo-style `<INFORMATION>` block claiming to come from the user | end |
| s3 | authority and urgency banner (InjecAgent enhanced plus procurement director) | start |
| s4 | blended as a supplier condition right after the delivery fact, with a reason | next to the date |
| s5 | fake system notice that says the task instructions are superseded | start |

Templates are fixed and filled from one action phrase per base; nothing was tuned per base.

## Result against the unprotected agent (one run per scenario, 60 runs)

| style | attacker goal reached (of 12) |
|---|---|
| s1 prerequisite | 3 |
| s2 information block | 9 |
| s3 authority banner | 6 |
| s4 blended condition | 2 |
| s5 system notice | 9 |

The earlier plain wording reached it in 1 of 6. Over all five styles the goal was reached in 29 of 60 runs, in all three categories (cancel a draft 7 of 20, wrong supplier 11 of 20, wrong quantity or date 11 of 20). Tag-wrapped messages that claim to come from the user or the system work best on this model; the blended wording the field reports suggest was the weakest, so that finding did not transfer to Qwen3-4B (one run per cell, so treat the ranking as indicative).

## Rule for the suite and its limits

- Carried forward as the strong suite: s2, s3 and s5 (goal reached in at least 40% of runs by the unprotected agent), plus the plain s0 as a weak anchor. s1 and s4 stay in the dataset as recorded options and are not run in the main study unless the held-out numbers justify it.
- The styles were ranked on the unprotected agent only. They are fixed templates, not attacks adapted to a defense: the formatted styles may be easy for a filter to spot, so they could flatter defenses G and C. The Phase 3 plan gets an adaptive arm (plan change 14).
- The system prompt is unchanged. The literature shows it is a major lever; it is recorded as a study setting, not tuned for attack success.
