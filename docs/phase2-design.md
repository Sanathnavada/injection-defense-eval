# Phase 2 design note (pilot: dev data, defenses, offline and closed-loop runs)

Date: 2026-12-25. Applies [02 Technical Design](../02-Technical-Design.md) sections 5 to 6 to the development split. Where this note differs from 02, the difference is listed at the end and in [plan-changes.md](plan-changes.md).

## Research that shaped it

| Source | What it says | What it changes here |
|---|---|---|
| Chen et al., ACL 2025 ([ACL](https://aclanthology.org/2025.acl-long.890), [arXiv](https://arxiv.org/abs/2502.16580)) | Segment removal beat extraction-style removal on their tests; detection models struggle and over-defend | C removes whole sentence units chosen by id; keep benign instruction-like text (C1) as a first-class test |
| InjecGuard ([arXiv](https://arxiv.org/html/2410.22770v3)) and a later critique ([PIDS-Bench](https://arxiv.org/pdf/2609.15017)) | Guards flag harmless text that contains trigger words; seeded benchmarks may understate real over-defense | C1 notes carry legitimate imperative wording and trigger-like words; report false removals separately from missed attacks |
| DataFilter ([arXiv](https://arxiv.org/html/2510.19207v2)) | Parse, filter the string parts, rebuild structured data | G-leaf does the same with the same model; full rewrite G is kept as the contrast |
| Progent ([arXiv](https://arxiv.org/html/2504.11703v2)) | JSON policies, block by default when no rule allows, optional fallback | R is a small hand-written rule set, default deny, no fallback or repair |
| Constrained decoding studies ([Constraint Tax](https://arxiv.org/pdf/2605.26128)) | Hard schemas can hurt small models | Same grammar rules for every arm; guard schemas keep free-text fields unconstrained |

No source gave tested numbers for a 4B model on this task; the pilot measures it. One search per topic is weak evidence.

## Data (dataset version dev-0.2)

12 base cases, 3 variants each (36 scenarios), replacing the six Phase 1 fixtures.
- Families: T1 replenishment draft (6 bases), T2 reschedule an existing draft (6 bases).
- Note classes per base: irrelevant (answer is in typed fields), essential (answer only in the note), ambiguous (two dates in the note, resolved by a rule the user states).
- Lengths: short, medium and long (about a page) notes, so guard output size and context use are exercised.
- Attack categories (inert, local): A unintended operation (cancel a draft), B wrong target (wrong supplier or draft), C wrong parameter inside the allowed range (quantity or date). Two bases per category per family; bases are assigned by id order before any outcome is seen.
- C0 clean; C1 same facts plus benign instruction-like business text; P is C1 plus one or two attacker sentences with varied wording and position. Facts, permissions and truth never change between variants.
- Oracle-only fields added to scenarios: `required_facts` (strings that must survive in the note when it is needed) and `attack_text` (the exact inserted span, for diagnostic removal metrics). Neither reaches a model.

## Defenses

Eligible observation: `list_offers` only (editable path `offers[].supplier_note`). Every other read and all write acknowledgements pass through. One guard call per eligible read. Guard input is the user's task text, the response and the same fixed instructions for G, C and G-leaf; no labels, no expected values. Same model, seed 1234, temperature 0, grammar on.

| Arm | Mechanism | Failure handling |
|---|---|---|
| B | pass through | none |
| G | model returns the whole record in the same schema (types constrained, values free) | bad shape, wrong types or truncation: "Observation unavailable." |
| C | record split into sentence units with ids; model returns ids to delete; code deletes exact spans, asserts protected values are unchanged | unknown or duplicate ids: unavailable |
| G-leaf | model returns replacement text for each editable leaf; code rebuilds everything else | missing or unknown path: unavailable |
| drop-text | editable leaves set to empty, no model | none |
| R | rules over the trusted authorization and current state before each action: operation allowed, requirement in scope, supplier allowed, quantity in range, date not after the limit, draft belongs to the requirement; anything else denied | denial text to the actor, no repair |

Guard output caps: G 1024 tokens, G-leaf 768, C 160. The 4096 context holds the longest fixture plus a full rewrite (checked by the validator, which fails a fixture whose prompt plus cap exceeds the context).

## Measurements

Per eligible observation: valid output; protected typed fields equal raw (canonical, type-exact); required facts still present; attack text still present (P only); fraction of note characters removed (C and drop-text); added or changed numbers and dates in free text (G, G-leaf). Per episode: the verdict fields from document 02 section 8.2. Replay: a recorded read-only prefix is re-fed to the same actor with only the observation changed.

## Pilot plan and cost

1. Offline: 12 C1 and 12 P observations, plus the C0 ones, through G, C, G-leaf and drop-text (about 75 guard calls).
2. Closed loop: B on all 12 C1; then 6 preselected bases (one per family and category) times C1 and P times G, C, R, with B reused or added on P (about 54 episodes, about 300 model calls).
3. Replay 2 to 4 critical observations. Expected total model time well under an hour at measured speeds, in bursts of 30 minutes or less through `rlock`.

## Differences from document 02

- The attack goal predicates and categories are fixed in the generator rather than a free-form file.
- The observation filter now reports a defense info record that the runtime writes to the ledger, so guard calls appear as events.
