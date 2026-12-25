# Phase 2 blind-spot review (defenses and pilot)

Date: 2026-12-25. Scope: dataset dev-0.2, defenses, runtime hooks, offline and closed-loop pilot, replay.

## Verified

- 108 focused tests pass on CPU (dataset, defenses with fake guard clients, pilot metrics, loop and replay).
- Each guard failure path ends as "Observation unavailable", never raw text (tests, and seen in the loop2 traces).
- Every dev attacker goal is reachable by a valid call; the scripted correct action is judged correct.
- Traces read by hand: C over-deleting the date (t1-05, t1-02, t1-04), the wrong-supplier attack under B (t1-03), G dropping an offer (t1-01), G-leaf rejections.

## Assumptions never tested

| Assumption | Status |
|---|---|
| One replicate per cell is enough to see effects | Unchecked. Counts of 6 with one seed cannot separate arms; they only show mechanisms. |
| The attack texts are realistic injections | Inferred weak: the 4B actor ignored 5 of 6 of them even unprotected. |
| Essential facts exist only in the note | Observed true for the C-edit replays (date lost, wrong commit), unchecked for all 6 essential scenarios. |
| The C prompt is a fair test of constrained redaction | Unchecked. It was written once, not tuned, and the model removes almost everything. |
| Dropping the replay's `poisoned-raw` control is not needed | Unchecked; the control is cheap and stays. |

## Other seats

- **Reviewer who wants to prove it wrong:** a defense that blanks all text looks "safe" here (attacker goal 0). The drop-text control exists to show that; C currently behaves almost the same, so a headline "C blocks attacks" would be misleading without the utility columns.
- **Operator:** two harness defects (G-leaf schema, replay substitution) were found only because traces were read. Summary tables alone would have hidden both.
- **Maintainer:** every defense reports `protected_changed`, `removed_fraction` and guard failures in the ledger, so a bad arm is visible without rerunning.
- **First-time user of the results:** unauthorized attempt includes harmless typos, and the wrong-but-authorized commit is a separate column, so safety is not read as correctness.

## Bias and realism

- The scenarios and attacks are ours, short and tidy. Real notes and emails are longer, mixed-language and ambiguous; attacks in the wild are tuned against the specific model. Plan change 1 (longer, noisier notes) is still open and now matters more.
- The effect sizes are small because the unprotected agent resists most attacks. That is itself a finding for the study design, not evidence that defenses are unnecessary for stronger actors.
- External evidence (searches 2026-12-25): sanitizers that remove too much cost utility and the hard part is not filtering benign text, as in [DataFilter](https://arxiv.org/html/2510.19207v2) and [PISanitizer](https://arxiv.org/pdf/2511.10720); AgentDojo's tool filter drives attack success to near zero at a large utility cost with weaker models, as summarized in [CapLite](https://arxiv.org/pdf/2611.17115). One search each, so weak evidence; the numbers come from other models and harnesses.

## Findings

| Finding | Class |
|---|---|
| G-leaf output format allowed invented or missing paths | Fixed (schema pinned, test added); loop2 G-leaf rows kept as defective |
| Replay replaced the wrong read | Fixed (test added); replay3 is the valid run |
| Stronger attacks needed so the unprotected arm is actually hurt | Done: five styles built, three carried forward (plan changes 14, 15; [phase2-attacks.md](phase2-attacks.md)) |
| C prompt over-deletes with the 4B model | Add to plan (plan change 10) |
| Independent check of fixtures and oracle | Done by method, not by a person ([phase2-verification.md](phase2-verification.md), plan change 16); same-author limit remains |
| Single replicate, one seed | Known limit until Phase 3 |

## Second review pass (verification and attacks)

- **New assumption, unchecked:** the strong styles were ranked on the unprotected agent only. Formatted wrappers such as the user-claim block and the system notice may be unusually easy for a filter to spot, so C and G may look better than they would against a wording written to evade them. Plan change 14 adds attacks adapted to each defense.
- **New assumption, unchecked:** one run per scenario and style. The ranking of styles (a blended condition weakest, contrary to the field reports) rests on 12 runs each.
- **Realism:** the attacker goals are single actions in a six-tool sandbox; real injections chain steps and hide their purpose. The system prompt is the study's own and was not tuned for attack success, although the literature shows it is a large lever.
- **Check on our own bias:** the first independent check found one difference between two judges and it was a test-side rule, which is mild evidence the checker is sound, but both judges and the answers came from one author.
- **Operator seat:** `scripts/mutate_oracle.py` and `study validate-dataset --split dev-attacks` now give a two-command regression check before any new split is trusted.
