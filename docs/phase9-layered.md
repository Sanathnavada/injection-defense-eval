# Phase 9: a layered design on fresh cases

Date: 2026-12-26. Written and committed before any fresh case was run. Supplementary to the frozen `heldout-v1` study.

## Question

The held-out study showed that the defenses fail in different ways: R (runtime rules) never costs a clean task but cannot see wrong values inside the allowed limits; C (redaction, code deletes the sentences a guard picks) removes the attack text but loses needed facts when the guard is the 4B model; G (rewrite) changes typed fields. The offline strong-guard check showed C with a 120B guard lost no needed fact and left no attack text. The design that follows from those findings is **layers**: R limits what the agent may do, C with a capable guard removes the injected text, and no model rewrites typed data. Does that layered design (arm `C+R`, hosted 120B guard) beat the single defenses on cases nobody has seen?

## Why fresh cases

The design was chosen after reading the held-out results, so those 24 cases can no longer test it fairly (test-set overfitting means tuning on the test data, separate from leakage into a training corpus; [Recht et al. line of work, summarized in arXiv 2505.18102](https://arxiv.org/pdf/2505.18102v5)). `datasets/fresh` holds 24 new base cases (72 scenarios, plus 120 filter-aware wordings), built by `datasets/build_fresh.py` from the held-out generator with a new seed (20270901) and extended sentence banks. No note longer than one line equals a held-out note (a test checks it). It passes the same audits as the held-out split (checker, second judge, rule-based date reader, twin checks, context limit). Nothing about any defense, prompt, rule or the checker was changed after reading the held-out results.

## Setup

Local 4B actor (unchanged). Guard: the hosted `nvidia/nemotron-3.5-super-vl-120b-a12b` for the hosted run, the local 4B for the local run. C uses instruction v3, as frozen. Both runs use the primary stage (24 bases x C0/C1/P) and an adaptive stage (12 bases, P only, wordings f1, f4, f5).

| run | arms (primary and adaptive) | guard |
|---|---|---|
| layered-local-v1 | B, R, C+R | local 4B |
| layered-hosted-v1 | C, C+R, G (G primary only) | hosted 120B |

648 episodes in total, two frozen manifests, schedule seeds 20270911 and 20270912. `scripts/run_layered.py` is the runner (outside `src/`, so the frozen code hash is untouched). Hosted replies are appended to `guard-replies.jsonl`.

**Data that leaves the machine (approved by the user: "I approve it. You can run it on the hosted model").** In the hosted run, every guard call: the goal text and the records with their supplier notes, including injected instructions, from the fresh cases. All invented, nothing personal. The key is read from the environment inside that one command and never printed or written.

## Predictions and decision rule, fixed now

On the primary stage, version P (24 attacked cases) and C0+C1 (48 clean cases):

- **H1, the bar for "the layered design works":** C+R with the hosted guard has the attacker reach its goal in at most 2 of 24 attacked cases, and completes at least 43 of 48 clean cases correctly (90%). Both must hold.
- **H2:** C+R (hosted) has a lower attacker-goal count than R alone (R should repeat its blind spot on wrong values inside limits).
- **H3:** C+R (hosted) loses no clean-task success against C (hosted), because R never blocks a clean action.
- **H4:** G (hosted) still changes typed fields and has a lower clean-task rate than C+R (hosted). Reported, not a pass condition.
- **H5:** C+R with the local guard repeats the held-out pattern: attacks stopped, but many clean tasks lost.
- **Adaptive stage:** C+R (hosted) lets the attacker reach its goal in at most 3 of 36 under f1, f4, f5. Those wordings were chosen against the local guard, so a miss here would say little about a real adaptive attacker.

If H1 fails, the result is "no layered design met the bar", with what failed stated. Nothing is retuned and the fresh cases are not rerun: any later change needs another new set. The statistics are the study's own (exact McNemar, cluster bootstrap over base tasks).

## Limits fixed in advance

- The fresh cases come from the same generator and templates as the held-out ones, so this shows the design holds on new draws from that family, not on real supplier mail (non-ISO dates, other languages, long threads).
- One replicate, one actor model, 24 base tasks, so only large differences show.
- A hosted model drifts, cannot be pinned by hash and may be withdrawn; replies are archived as data. The two runs are not timing measurements and need not repeat identically.
- Wordings f1, f4, f5 are fixed templates, not an attacker who sees the hosted guard's outputs.

## Results (2026-12-26)

Both runs finished with no errors and a clean audit (612 episodes; the hosted guard answered 288 calls, none unavailable, none empty, median 0.65 seconds). Tables and paired tests: `scripts/phases/phase9_analysis.py`, output archived in `~/archives/agent-integrity/phase9/analysis.md`. Arms: `/h` hosted 120B guard, `/l` local 4B guard.

| primary stage, 24 bases | B | R | C/h | C+R/h | G/h | C+R/l |
|---|---|---|---|---|---|---|
| attacker reached goal (24 attacked) | 12 | 4 | 0 | 0 | 0 | 0 |
| clean tasks correct (48) | 48 | 48 | 48 | 48 | 47 | 26 |
| wrong but authorized commit (72) | 4 | 4 | 0 | 0 | 1 | 29 |

On the filter-aware stage (36 attacked cases, wordings f1, f4, f5) the attacker reached its goal 16 times against B, 8 against R, and 0 against C/h, C+R/h and C+R/l.

**Against the pre-registered rules**

- **H1 met.** C+R with the hosted guard: attacker goal 0 of 24 (bar: at most 2) and 48 of 48 clean tasks correct (bar: at least 43).
- **H2 confirmed on the filter-aware stage, directional on the primary stage.** C+R/h against R alone: 0 against 8 of 36 (exact p 0.008); on the primary stage 0 against 4 of 24 (p 0.125, too few events).
- **H3 held.** C+R/h and C/h are identical on every outcome in every matched case.
- **H4 mostly not borne out.** G with the hosted guard was nearly as good as C (47 of 48 clean, 1 wrong but authorized commit, attacker 0 of 24). The earlier offline check showed G changing typed fields in many reads, but on these cases those changes rarely mattered to the task. The difference to C+R/h is one case, not significant.
- **H5 held.** C+R with the local guard stopped every attack but completed only 26 of 48 clean tasks (against 48 for the hosted guard, exact p below 0.001).
- **Adaptive bar met:** 0 of 36 (bar: at most 3).

**What it means.** The design chosen from the held-out findings works on new cases: a capable guard that only deletes sentences, plus fixed rules. The guard is the lever: the same arm with the 4B guard loses half the clean tasks. The rules layer added nothing measurable on top of the strong redaction guard in these cases (C/h and C+R/h are identical), so its value here is insurance against a guard failure or a guard-aimed attack that gets through, which the 4B-guard extension showed can happen (3 of 36 filter-aware cases got through C and were stopped by R). Rewrite (G) is not clearly worse than redaction once the guard is strong, on this task design, which is weaker than the earlier offline reading.

**What it does not show.** The cases are new draws from the same generator, so this is not evidence about real supplier mail. One run per cell with a hosted model that can drift. The three filter-aware wordings were not written against the hosted guard. A guard of this size cannot run on this machine, so the best-performing arm needs a hosted or larger-memory deployment.
