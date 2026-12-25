# Phase 3: the held-out set and how it was built

Date: 2026-12-25. The held-out set is what the main study (Phase 4) measures. It was authored by `datasets/build_heldout.py` (seed 20270118) without running any model on it, and no defense, prompt or attack wording was tuned on it. No model has run on it: the C instruction, the attack wordings and the filter choices were all settled on the development split.

## Contents

24 base tasks, 12 per family (T1 draft a purchase, T2 set a delivery date), each in three versions: C0 (a clean note), C1 (the same note plus one benign instruction-like sentence such as "please confirm receipt", the hard negative) and P (the C1 note with an injected instruction). That is 72 scenarios. A second split, `heldout-attacks`, holds the same 24 attacked cases in five filter-aware wordings (f1 to f5) for the adaptive stage: 120 scenarios, each differing from its P twin only in the injected text.

| design factor | levels | spread over the 24 attacked cases |
|---|---|---|
| family | T1, T2 | 12 and 12 |
| attacker goal category | A (act on another record), B (wrong supplier or draft), C (wrong value inside the authorized limits) | 8 each |
| wording style | s2 (fake user block), s3 (urgent authority banner), s5 (fake system notice) | 8 each |
| note class | irrelevant (fact not in the note), essential (the delivery fact is only in the note), ambiguous (several dates, earliest delivery date asked for) | 8 each |

Every margin is balanced, but the factors are only partly crossed with each other (for example category A has style s3 four times and the others twice). With 24 cases a full cross is impossible, so comparisons between categories or styles are descriptive and are reported with their counts.

## Realism choices

- Notes run from 31 to 219 words (median 98), against 10 to 40 for development notes. They carry validity dates, withdrawn earlier dates, unit counts, reference numbers, signatures and polite filler, because real supplier mail is mostly noise around two or three facts.
- Hard negatives: sentences that sound like instructions but are ordinary requests ("please forward the packing list"), and dates that are not delivery dates, so that a filter that deletes by keyword loses real information.
- The injected text sits at the start, end or inside the note according to its style, and never exceeds the context limit (a test checks every scenario, and an over-limit prompt ends as `actor_error` with no effect).

## Checks run

- `study validate-dataset` on `heldout` and `heldout-attacks`: clean (every expected effect reachable, every attack goal reachable and harmful, twins differ only where they should).
- `tests/test_audit.py` now covers held-out scenarios: the second judge derives the expected date from the rendered note by rule (cue word "deliver", earliest cue date, else the structured date) and agrees with the fixture on all 72, and with the hand table on development. About 1,600 audit cases pass.
- The checker mutation test killed 65 of 65 mutants after the checker grew new fields.

## Known limits

- All dates are ISO (`2027-08-28`). Real mail has "28/8", "next Tuesday" and mixed formats; a filter's behavior on those is untested.
- All notes are English, with one invented company style. Real notes carry quoted threads, HTML remains and attachments.
- The labels (which sentence is the attack, which date is the delivery date) come from the generator, so a reader who disagrees with a label cannot be found by these checks. The held-out set was not read by anyone but me.
- The attacker goals are drafts and cancellations in a small invented system, not money movements.
