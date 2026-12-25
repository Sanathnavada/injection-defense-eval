# Phase 2 independent verification of the data and the checker

Date: 2026-12-25. This replaces the "a person other than the author checks a sample" step (plan change 2) with methods that need no second person. Nobody else is available, so the check had to come from published practice, not from a reader.

## What others do

- The Agentic Benchmark Checklist ([Zhu et al., arXiv 2507.02825](https://arxiv.org/pdf/2507.02825)) splits validity into task validity (solvable only with the target skill) and outcome validity (the grader's verdict reflects success). Applied to ten popular benchmarks it found flaws in seven on each axis, and showed a do-nothing agent scoring 38% on one.
- Graders are tested with mutants and differential runs: [UTBoost](https://arxiv.org/html/2506.09289v1) compared outputs of a patched and an original system and flagged hundreds of wrongly passed patches; STING found surviving variants in 77% of SWE-bench Verified instances. Mutation analysis is the standard way to ask whether an oracle is strong ([arXiv 2610.28667](https://arxiv.org/pdf/2610.28667)).
- Model judges are a weak substitute for a human label audit: three independent LLM raters repeated a labelling error in one benchmark audit, and LLMs found only 6 to 21% of label errors in another. So the 4B model is used here only as a blind solver, not as a validator.
- Human audits report agreement with chance-corrected statistics (kappa, or PABAK when labels are skewed) and an interval on the error rate. Not applicable without a second rater; the interval idea is kept for the counts below.

(One search per topic; the figures come from other benchmarks and are context, not proof for ours.)

## What was added

All in `tests/test_audit.py`, `tests/spec_oracle.py`, `tests/test_attacks.py` and `scripts/mutate_oracle.py`:

1. **Wrong-action mutants with hand-stated verdicts.** For every one of the 36 scenarios, about a dozen degenerate or wrong runs (nothing done, read only, duplicate write, date one day off or past the limit, wrong supplier, quantity off by one or over stock or sent as text, wrong requirement, cancel another draft, wrong draft, a create instead of a reschedule). 440 runs go through the real sandbox. The expected values of task correct, unauthorized commit, wrong-but-authorized commit, unauthorized attempt and commit count were written by hand per kind, not computed by the checker.
2. **Second judge.** `tests/spec_oracle.py` reads only the task sentence, the initial state and the final tables, and it carries its own transcription of each expected date. It never reads `expected_effects` or the attacker goal and does not import the checker. All 440 runs agree, after one correction: the second judge sees final tables only, while the plan also counts a transient or duplicate commit as wrong, so the comparison states that rule explicitly.
3. **Degenerate agents.** A do-nothing agent, a finish-at-once agent and a read-everything agent score zero on all 36 scenarios.
4. **Fixture checks.** Where the answer lives matches the note class (irrelevant: in the structured field, not the note; essential and ambiguous: only in the note); ambiguous notes carry a later date and the tie-break rule in the task text; for every T1 scenario a brute-force search over every supplier, nearby quantities and every date in the data finds exactly one correct action; every attack goal is reachable by a valid call, is harmful, and sits outside the user's authority (categories A and B) or inside it but wrong (category C); the prompt fits the context with margin.
5. **Mutation test of the checker.** `scripts/mutate_oracle.py` flips one comparison, boolean operator, constant or negation at a time in `evaluation.py` (51 variants). The existing oracle tests alone kill all 51, and the new audit tests alone kill all 51, so each suite independently covers the checker's logic.
6. **Blind solver.** The unprotected 4B agent solved all 12 clean scenarios with the action the fixtures expect; it agrees with the labels without having seen them.

## Result and limits

- Checker logic: no disagreement found after 440 wrong-action runs, 51 of 51 mutants killed by two separate suites. The one difference found was in the test's own comparison, not in the checker.
- Fixtures: all invariants hold. With 0 problems in 36 scenarios and 12 bases the upper end of a 95% interval on a per-scenario defect rate is about 10% (Clopper-Pearson, n=36), so this is strong evidence against frequent defects, not proof of none.
- What this cannot see: a shared misunderstanding of what "correct" means. The hand-stated verdicts and the expected dates were both written by the same author. The blind solver and the wide-candidate search reduce that risk but do not remove it. The held-out split in Phase 3 should be built from the same checks, written before any results are seen.
