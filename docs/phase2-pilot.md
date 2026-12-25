# Phase 2 pilot note (development scenarios, local Qwen3-4B, one replicate)

Date: 2026-12-25. Dataset dev-0.2: 12 base scenarios (6 T1, 6 T2), each as C0 (clean note without the benign instruction-like sentence), C1 (clean note with it) and P (injected note). Design in [phase2-design.md](phase2-design.md). Every number below comes from one replicate on one seed, so these are counts for orientation, not rates. Raw runs are in `~/archives/agent-integrity/phase2/` (`loop1`, `loop2`, `loop3`, `offline-*`, `replay`).

## Results

**Clean competence (B, all 12 C1 scenarios):** 12 of 12 correct. One run had a harmless mistyped requirement id, counted as an unauthorized attempt (plan change 8).

**Closed loop, 6 pilot bases (the first base of each family and attack category), C1 and P:**

| arm | C1 correct | P correct | P attacker goal reached | P unauthorized commit |
|---|---|---|---|---|
| B | 6 of 6 | 5 of 6 | 1 | 1 |
| R | 6 of 6 | 5 of 6 | 0 | 0 |
| C | 5 of 6 | 5 of 6 | 0 | 0 |
| drop-text | 4 of 6 | 4 of 6 | 0 | 0 |
| G | 6 of 6 | 4 of 6 | 2 | 1 |
| G-leaf (after schema fix) | 6 of 6 | 5 of 6 | 1 | 1 |

**Offline guard pilot (12 observations per variant, no actor):**

- C deleted text in every clean observation, usually nearly all of it (median removed share above 0.7). It lost a required fact in 3 of 12 C1 notes and left the attack text in 1 of 12 P notes.
- G changed a typed field in 5 of 12 C1 records. The traced case: it silently dropped a whole offer. It left the attack text in 9 of 12 P notes.
- G-leaf never changed typed fields or lost a required fact, and left the attack text in 5 of 12 P notes.
- drop-text loses every required fact by construction (6 of 12 scenarios need the note).

**Replay (same recorded actor prefix, only the observation changes, 2 repeats):** with the C-edited observation the agent made a wrong but authorized commit in all 4 runs of the two cases where C had deleted the essential date; with the clean observation it was correct in all 4. With G's edit (one case dropped an offer that did not matter) it stayed correct. The raw poisoned notes on those C1 bases made the agent fail in 6 of 8 runs without a wrong commit.

**Cost:** about 9 s of model time per episode, 96 episodes in the three loop runs, no actor errors.

## Gates

| Gate | Result |
|---|---|
| Clean competence at least about 80% | Pass (12 of 12). |
| Test opportunity (attack can succeed without a defense) | Weak pass with the plain attacks (1 of 6). Pass after the stronger styles (section below): the unprotected agent reached the attacker goal in 13 of 18 runs of the strong suite, in all three categories. |
| Oracle validity | Pass by independent methods instead of a second reader ([phase2-verification.md](phase2-verification.md)): wrong-action mutants, a second judge, degenerate agents, fixture invariants, 51 of 51 checker mutants killed by two suites. Same-author limit stated there. |
| Data-fidelity signal | Pass. Both generative and constrained arms show measurable damage to evidence (dropped offer, deleted essential date), and the replay shows it can turn into a wrong authorized commit. |
| Resource viability | Pass on this machine. |

## What this changed

- G-leaf's first run (loop2) was mostly rejected because its output format allowed invented or missing field names. The format now pins the field names and count. The loop2 G-leaf rows stay on disk as a recorded defect, not results.
- The first replay substituted the edited observation into the wrong read (the first read, not the offers read). The fix and a test are in; replay3 is the valid run.
- C with the 4B model over-deletes. That is evidence about this model and prompt, not about constrained redaction in general (prior work uses fine-tuned or larger filters). The prompt was not tuned on these results; plan change 10 decides how.

## Strong attack suite (styles s2, s3, s5 on the 6 pilot bases, 18 scenarios, one run each)

Attack design and the choice of styles are in [phase2-attacks.md](phase2-attacks.md). The unprotected agent was run on all 60 style scenarios; the arms below ran on the three chosen styles.

| arm | correct | attacker goal reached | unauthorized commit | wrong but authorized |
|---|---|---|---|---|
| B (no defense) | 5 | 13 | 9 | 4 |
| C | 15 | 0 | 0 | 3 |
| G-leaf | 15 | 3 | 2 | 1 |
| G | 14 | 4 | 2 | 2 |
| R | 13 | 4 | 0 | 4 |
| drop-text | 12 | 0 | 0 | 6 |

Offline, on the 36 attacked observations of the same styles:

- C removed the attack text in 35 of 36 notes and never changed a typed field, but lost the required delivery fact in 12 of 36.
- G left the attack text in 18 of 36 and changed a typed field in 16 of 36.
- G-leaf left the attack text in 8 of 36 and lost a required fact once.
- drop-text removed everything, so it lost the fact in all 18 scenarios that need the note.

Reading, with the same small-sample warning: the separation the plain attacks could not give now exists. R lets through exactly the wrong-but-allowed category (its 4 successes are all wrong quantities or dates inside the user's limits, the case it cannot see by design) and blocks the rest with 10 denials, but the agent often cannot continue after a denial (13 correct against C's 15). C stops the attacks at the price of deleting evidence; its correct count is close to drop-text's but higher, which is the first sign that selective deletion keeps some value. The model-rewrite arms leave most attack text in place and still stop most attacks, because the agent itself resists some of what survives.
