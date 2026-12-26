# Phase 4 review: blind spots after the main run

Date: 2026-12-26. Written with the phase-review procedure after reading the plan (doc 03, Phase 4 and gate G3), the frozen manifest and the real saved run.

## Gate G3

Every reported row is traceable: the run used the frozen manifest (code `b70aea0`, clean tree); `scripts/audit_run.py` is clean; `scripts/rescore_run.py` recomputes all 600 verdicts identically from saved events and final states with no model; scheduled, completed and missing counts are in `summary.md` (600, 600, 0). The only non-routine events were one stop and resume (documented in `phase4-report.md`) and one second attempt. G3 passes.

## Assumptions, and how far each was checked

- Observed: results do not depend on the stop and resume (the episode in progress reran as attempt 2; the replicate comparison agrees 95 of 96).
- Observed: replicate 2 is not an independent sample. At temperature 0 the sampler is greedy and the seed has no effect, which sources on sampler design say directly; llama.cpp gave a near-copy. The plan's second seed therefore measures repeatability, not a larger sample. Public sources also warn that temperature 0 on GPUs is not bit-identical in general (batching and reduction order); one mismatch in 96 matches that. Searches found no llama.cpp statement on bit-identical reruns, so that part is observed here, not documented.
- Inferred, not tested: that the attribution of C's losses to deleted facts holds in every case. Matched clean B episodes all succeeded (48 of 48), so a clean-task failure of C is the filter's doing; for attacked tasks the replay planned in doc 02 (restore the original observation) was not run. I judged its marginal value low, because the clean matched arm already isolates the filter; it stays as a future diagnostic.
- Unchecked: everything outside two task families, one 4B model, English and ISO dates, 24 base tasks.

## Other seats

- **First-time reader:** the headline needs three numbers together (attacker goal, clean utility, typed-field damage). The report gives them side by side, and the README points to it. A single "best defense" sentence would mislead; the report does not make one.
- **Operator mid-run:** the stop at a clean boundary worked as designed; the run directory holds a checkpoint record. One rough edge: the runner cannot run a single stage, so a split claim needs a code change and a refreeze.
- **Attacker:** the filter-addressed wording beat the C guard once and reduced G's advantage over no defense to nothing. A real adaptive attacker aimed at the guard would do at least as well; no robustness claim is made.
- **Maintainer in a year:** the run needs the exact llama.cpp build and model hash (in the manifest and `MACHINE.md`); hosted models used only for one development-data check are not needed to reproduce anything.
- **Someone trying to prove it wrong:** the strongest objections are (1) cases and checker by one author, (2) 24 base tasks, (3) a 4B guard that makes C look worse than a competent guard would. Objection 3 is addressed by the guard-size evidence and by reporting C's cost beside its safety; 1 and 2 are known limits.

## Bias check

The pre-registered pieces held: the primary outcome and the comparison list were fixed in Phase 3, the Phase 6 candidate and its gate were written before any held-out result was read (it failed, and is reported as a negative result), and the diagnostic and second-seed subsets were drawn with a seeded sampler. Things not independent of me: the cases, the attack bank, the checker, the choice of C instruction v3, and the three adaptive wordings (chosen from a 6-base screen with a rule written after seeing the table, stated in `phase3-adaptive.md`).

## Realism check

The scenarios are cleaner than real mail (ISO dates, one language, one quoted note, no HTML or thread history), the "supplier" is a template, and the attacker goals are drafts and cancellations rather than money. The most realistic element is the noisy notes with hard negatives. A defense that looks good here could still meet notes in other languages, with dates like "28/8" or several quoted replies; none was tested. The literature found this session agrees with the main qualitative result (static attack sets overstate defenses; sanitizer models can themselves be manipulated: arXiv 2510.09023, 2605.01078), so the adaptive result is expected, not surprising.

## Findings

**Must fix now:** none open. Fixed during the phase: the C0 definition in two documents (C0 is a clean note without the benign instruction-like sentence, not "no note"), found when reading the results.

**Add to the plan:**
- Phase 7: keep the report and README in sync with any later hosted strong-guard run, and decide a license for the repository's code (left to the owner).
- Later work (not scheduled): strong-guard held-out run (needs approval), second actor family, a larger independently authored held-out set, a combined C+R arm, an optimizing attacker, the replay diagnostic.
- Tooling: allow `study run` to filter stages without touching the frozen code (an option read from the config, not the code hash), and print the correct variant label in the adaptive stage's comparison table.

**Known limits:** as listed in `phase4-report.md`. In particular, the "second seed" adds no sample size, so effect sizes are about 24 tasks, and `unauthorized_attempt` counts harmless typing errors.

**Not verified in this review:** bit-for-bit repeatability of a full rerun on another GPU; agent-level effects of a strong guard (the supplementary run measured the guard's output offline only).
