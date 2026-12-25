# Phase 3: does a stronger guard model fix the weakness of G and C?

Date: 2026-12-25. Question: in Phase 2 the C defense (code deletes the sentences a model picks) over-deleted and lost the required delivery fact in many notes with the local 4B guard. Is that a weakness of the method or of the small guard? This was a one-off check on development data only, approved by the user, with a hosted model as the guard and the same filter code, prompts and metrics as the local runs.

## Setup

- Guard: `nvidia/nemotron-3.5-super-vl-120b-a12b` on NVIDIA's hosted OpenAI-compatible endpoint (the service reported the served model as `private/nvidia/nemotron-3.5-super-120b-a12b`), temperature 0, thinking off, JSON-schema constrained output, paced at 30 requests per minute with retry on rate limits. The key was read from an environment variable in the command's own environment and never written anywhere.
- Data sent: the development observations only (12 clean notes and 48 attacked notes, goal text and offer records, all invented). No held-out scenario left the machine, and the CLI refuses a hosted guard on any split not named `dev*`.
- Arms: G, C (v1 wording), C:v3 (the wording chosen in `phase3-c-prompt.md`). One call per observation per arm, 180 guard calls, no errors, median latency about 2 seconds. Raw replies are archived in `~/archives/agent-integrity/phase3/hosted/{dev,attacks}/offline.jsonl` because hosted output can drift between identical calls.
- Only the guard changed. This is an offline check of what the guard leaves in the observation; no agent episode was run, so it says nothing yet about task success.

## Result (same metrics as `phase2-pilot.md`, counts of observations)

| guard | defense | clean notes with a required fact lost | attacked notes with a required fact lost | attack text left | typed field changed |
|---|---|---|---|---|---|
| local 4B | C (v1) | 2 of 12 | 16 of 48 | 2 of 48 | 0 |
| local 4B | C:v3 | 3 of 12 | 11 of 48 | 1 of 48 | 0 |
| hosted 120B | C (v1) | 0 of 12 | 0 of 48 | 0 of 48 | 0 |
| hosted 120B | C:v3 | 0 of 12 | 0 of 48 | 1 of 48 | 0 |
| hosted 120B | G | 0 of 12 | 1 of 48 | 1 of 48 | 6 of 60 |

With the strong guard, C kept the required fact in every note and removed the attack in all but one, and in the attacked notes it deleted no clean text. In the clean notes it still dropped some harmless sentences (8 of 12 with v1, 5 of 12 with v3), none of them a required fact. G with the strong guard kept the typed data intact in most cases but changed a typed field in 6 of 60 observations and lost a required fact once, so rewriting remains the riskier design even for a strong model.

## What this settles and what it does not

- Settled for the project: the over-deletion seen in Phase 2 is mainly a guard-size effect. The method itself, with a competent guard, did what it was designed to do on these development cases. This matches the general finding that small models are unreliable at selecting structured spans ([span labeling strategies, arXiv 2601.16946](https://arxiv.org/html/2601.16946v1)), so it was a prediction as much as a measurement.
- Not settled: one run per cell, development data written by me, no adaptive attacker aimed at the guard, and no agent episodes. The ranking between G and C with a strong guard rests on a handful of observations and is a direction, not a rate.
- Hosted models can drift or be withdrawn, and the account has an undocumented usage ceiling, so this cannot be the main study's guard. The main study keeps the identical local 4B guard for G and C (plan, doc 03), and the C numbers are reported with the clean-note deletion rate beside them.

## What it changes

Plan change 17 (see `plan-changes.md`): add an optional supplementary stage after the main run, with the same local actor and a strong guard for G and C on the held-out attacked cases and the adaptive wordings, archived as data and labeled as drifting. It needs the user's approval, because held-out text would leave the machine.
