# Extensions after the main study: a second assistant model and a combined arm

Date: 2026-12-26. Written and committed before either extension was run. Both are supplementary: they do not replace or reinterpret the frozen `heldout-v1` result.

## Extension 1: a second assistant model (hosted)

**Question.** Do the Phase 4 conclusions depend on the 4B assistant? The held-out cases, the arms B, G, C and R, the local 4B guard for G and C (instruction v3) and the checker are unchanged. Only the acting model changes to `nvidia/nemotron-3.5-super-vl-120b-a12b` on NVIDIA's hosted endpoint (thinking off, temperature 0, JSON-schema constrained actions, 30 requests per minute, retries on rate limits). 288 episodes (24 base tasks x 3 versions x 4 arms), one replicate, schedule seed 20270501 (`configs/second-actor.json`, frozen manifest in the archive).

**Data that leaves the machine (approved by the user: "do option 1").** Every held-out scenario text the assistant reads: the goal, the records and the (filtered or raw) supplier notes including the injected instructions, plus the actions it proposes. All invented, nothing personal. The key is read from an environment variable inside the run command only, and the CLI refuses a hosted actor on held-out text unless `--allow-heldout-to-leave-machine` is given.

**Predictions, stated before the run** (from model-size and prompt-injection literature that small models tend to ignore injections rather than refuse them, and that larger models follow them more reliably when they look authoritative, [arXiv 2510.09023](https://arxiv.org/html/2510.09023v1), [arXiv 2604.27202](https://arxiv.org/abs/2604.27202)):

1. The stronger assistant completes clean tasks at least as well as the 4B one (near 100% under B).
2. The unprotected arm B is still attacked successfully. The direction is genuinely uncertain: a stronger assistant may resist more, or follow the injected instruction more faithfully. I do not predict which.
3. C keeps its large clean-task cost, because it comes from the local 4B guard (unchanged), not from the assistant.
4. R's blind spot (wrong values inside the limits) is unchanged, because it is independent of the assistant.
5. G's typed-field damage is unchanged, because the local guard does the rewriting.

**What would change my reading.** If B's attacker-goal rate is near zero with this assistant, the attack comparison cannot separate the defenses and the report will say so and rely on the utility and fidelity columns. Predictions 3 to 5 failing would mean the Phase 4 mechanisms depended on the assistant.

**Limits fixed in advance.** A hosted model can drift or be withdrawn and cannot be pinned by hash; the manifest records its name and the date only. Replies are archived as data. The run is not a timing measurement and need not repeat identically. One replicate, so intervals describe 24 tasks.

## Extension 3: a combined arm (C+R)

**Question.** Do redaction and runtime rules cover each other? The new arm `C+R` runs the same constrained-redaction filter (guard model, instruction v3) and the same runtime policy together, on the frozen design: the local 4B actor and guard, 24 bases x 3 versions (72 episodes) plus the three filter-aware wordings f1, f4, f5 on the 12 diagnostic bases (36 episodes), configs/combined-arm.json. The matched reference results (B, C, R) are the already saved frozen run; at temperature 0 the local actor repeated 95 of 96 outcomes, so these are matched pairs in practice (`scripts/compare_runs.py`).

**Status: exploratory.** The idea came after the main results were read, so it is not a pre-registered confirmation. What is fixed in advance:

- Expectation: attacker goal for C+R is no higher than the lower of C and R (R catches attacks on other records and suppliers, C removes attack text); clean-task success is about equal to C's, because C's utility cost comes from deleted facts that R cannot restore.
- A combination "helps" only if, in the filter-aware stage, it lowers attacker goal below C's while its clean-task rate stays within 5 percentage points of C's. Otherwise the result is "no benefit over C alone", which is the expected outcome.
- It is reported whichever way it falls, with the exact paired counts, and never counts as a recommended defense on its own, because C's utility cost remains.
