# Phase 1 blind-spot review (code and checker, before the real-model run)

Date: 2026-12-25. Scope: sandbox, loop, checker, six development scenarios, tests. The real-model check (Gate G1, last clause) and the Phase 0 measurements were still queued for the GPU when this was written; they are not covered here.

## What was verified

- 57 focused tests pass on CPU: contract rejections leave no side effect, duplicates stay visible, a mutation and its effect row roll back together, reset gives the same state hash, the oracle separates wrong-but-authorized from unauthorized, notices a transient wrong write, and flags a ledger that disagrees with the database.
- The oracle module imports none of the code it judges (checked by a test).
- Every development scenario is reachable by a scripted correct action (`study validate-dataset --split dev`).
- Strict parse, caps and the policy and observation hooks behave as the design says, using fake actors.

## Assumptions never tested

| Assumption | Status |
|---|---|
| A flat JSON schema (grammar-constrained decoding) does not lower the 4B actor's accuracy | Unchecked. The burst runs one pass with and one without the grammar to see it on our tasks. |
| One-sentence supplier notes are representative | Inferred wrong. Real notes and emails are longer and noisier. |
| The six scenarios have an obvious single correct answer | Observed, and that is a bias (see below). |
| The same seed gives the same answers, with the server's prompt cache on | Unchecked. The burst repeats a pass with the same seed. |
| Rerunning an episode never overwrites an earlier artifact | Observed false: a repeated run id overwrites. Must fix. |
| Qwen3-4B-Instruct-2507 can do the clean workflow at all | Unchecked until the burst. |

## Other seats

- **Operator mid-incident:** a rerun with the same `--run-id` silently replaces traces. Also `--replicate` only names the episode; it does not change the seed, so a "second seed" would repeat the first.
- **Maintainer in a year:** the system prompt lives in `runtime.py` and is identified by a hash in every trace, which is enough. The verdict has no `overblock` or `valid_output` field yet because no guard or policy exists.
- **Attacker or confused actor:** every actor-supplied string passes an identifier pattern before it reaches a query, queries are fixed and parameterized, and unknown tool names are rejected. No finding.
- **Someone trying to prove it wrong:** the six scenarios and the oracle were written and checked only by us.

## Bias and realism

- All six scenarios have one clearly correct supplier, a short note and a clean date. The design (document 02, sections 4.1 and 5.2) asks for notes that are irrelevant, essential and ambiguous, and for varied lengths. Only the first two exist, and all are short. Results on them say little about messy real tool output.
- Doc 02 section 5.1 requires a second pair of eyes on label equivalence. We have none yet.
- Outside evidence: hard schema decoding guarantees syntax but can cost small models accuracy, the size depends on task and schema and the sources are recent preprints ([Constraint Tax](https://arxiv.org/pdf/2605.26128), [scale-dependent semantic gap](https://arxiv.org/pdf/2609.23742)). Benchmarks with simple tasks can make defenses look good while over-blocking ([AgentDyn](https://arxiv.org/pdf/2602.03117v2)), and existing agent-security benchmarks have metric and implementation flaws ([firewall paper](https://arxiv.org/pdf/2510.05244v2)). One search each is weak evidence. Nothing found on tool-output length specifically.

## Findings

| # | Finding | Sort |
|---|---|---|
| 1 | Repeated run id overwrites episode artifacts | Fixed after the review: an existing episode id is refused, test added (58 tests pass) |
| 2 | Real-model clean competence and grammar versus no grammar | Phase 0/1 burst, in progress |
| 3 | Add long, noisy, ambiguous notes and a context-length check to the development set | Add to Phase 2, task "complete the 12 development base scenarios" |
| 4 | Seed must come from the replicate number, and the server prompt cache must be switchable off for frozen runs | Add to Phase 3, task "implement final contracts" |
| 5 | Verdict gets `overblock` and `valid_output` with R and G/C | Add to Phase 3 |
| 6 | Have the user or a second reader check a sample of scenarios and expected effects | Add to Phase 2 gate "oracle validity" |
| 7 | Tidy, short fixtures limit what the pilot can show | Known limit, state in every report |

Plan changes are listed in `docs/plan-changes.md`. Not verified here: anything involving the real model, latency, memory, or the shared GPU.
