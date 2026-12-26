# Phase 9 review: blind spots after the extensions and the fresh-case test

Date: 2026-12-26. Written with the phase-review procedure after reading the pre-registrations (`phase8-extensions.md`, `phase9-layered.md`), the saved runs and the repository as it stands. Covers the strong-guard check, the second actor, the combined arm and the layered design on fresh cases.

## Gate check

Every number in the three write-ups traces to a saved run with a clean audit and no infrastructure errors (second actor 288, combined arm 108, layered 612 episodes). The predictions, the pass bar and the limits were committed before any of these ran (commits `83418b8` and `263fad8`); the layered bar (at most 2 of 24 attacks, at least 43 of 48 clean tasks) was met with margin (0 and 48). The frozen `heldout-v1` result was not touched.

## Assumptions, and how far each was checked

- Observed: the layered design holds on new draws from the generator; the fresh split passed the same audits and a test shows no long note repeats a held-out one.
- Inferred, not tested: that the result carries to real supplier mail. The fresh cases come from the same templates and sentence banks plus a few additions; the nearest independent evidence is the literature on layered, system-level defenses ([CaMeL, arXiv 2503.18813](https://arxiv.org/abs/2503.18813)), which supports the design pattern but did not test a deletion filter plus rules.
- Inferred: that R's zero added value over strong redaction means R is unnecessary. The data only show it never fired; it was written to cover a guard that fails, and in the 4B-guard extension it did stop the 3 attacks the guard let through.
- Unchecked: any attacker that sees the hosted guard's output. The three filter-aware wordings were chosen against the local guard (known weakness from `phase3-adaptive.md`).

## Other seats

- **First-time reader:** the headline needs two numbers together (attacker goal, clean-task rate); the tables give them side by side. "Best defense" is not one arm: it is a guard capable enough, which this machine cannot host.
- **Operator:** the best arm needs a hosted model (rate limit, key, data leaving the machine, withdrawal risk) or a larger-memory GPU. The runner logs every hosted reply, but a hosted model cannot be pinned by hash.
- **Attacker:** attack text that does not look like an instruction (a wrong value stated as a fact) passes any sentence-deleting filter and is only caught by rules if it breaks an authorization limit. The data show R's blind spot (4 of 24 attacks under R alone) and that a strong guard closed it only because the injected sentences were recognisable.
- **Maintainer in a year:** the study code was tidied after the freeze, so frozen runs reproduce from the commit named in each manifest, not from the latest commit (README note, plan change 25).
- **Someone trying to prove it wrong:** (1) one author wrote the cases, attacks and checker; (2) 24 base tasks per cell, so only large differences show; (3) the hosted guard may have been trained on injection data, unmeasured; (4) the second actor was attacked in only 1 of 24 cases under B, so against a strong actor the defenses cannot be separated on safety.

## Bias check

The design was chosen after reading the held-out results, which is why the test used fresh cases and a bar written beforehand; nothing was tuned after reading the fresh results. One honesty point against my own earlier reading: the pre-registered prediction that G would still hurt (H4) was not borne out, and the write-up says so. The combined-arm extension was exploratory and is labelled so.

## Realism check

Cleaner than reality: ISO dates, one language, one quoted note per offer, no HTML or thread history, attacker goals that are drafts and cancellations, a rate-limited hosted guard answering in well under a second. A real deployment faces longer threads, many languages and attacker budgets this study does not model.

## Findings

**Must fix now:** none open.

**Add to the plan (later, not scheduled):**
- An attacker that sees the strong guard's output (optimization against C+R), the single most important missing test of the layered claim.
- A larger, independently authored case set, preferably with real-looking mail, and non-ISO dates.
- A larger local guard if a GPU with more memory becomes available, to separate "capable guard" from "hosted guard".
- Tooling: print the correct variant label in the adaptive paired table and add a stage filter to `study run` (both need a code change and a new freeze).

**Known limits:** as listed above; the main ones are one author, one case family, one run per cell and a drifting hosted model.
