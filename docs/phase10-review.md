# Phase 10 review: blind spots after the two realism checks

Date: 2026-12-27. Written with the phase-review procedure after reading the pre-registration (`phase10-realism.md`), the saved runs and the repository as it stands. Covers the messy-notes run (360 episodes, audit clean) and the AgentDojo banking run (three arms, 16 clean tasks and 48 attacked pairs each).

## Gate check

Messy: 360 of 360 episodes completed, no infrastructure errors, audit clean, the four predictions written before the run, all met; the pre-set rule for a changed ranking fired (Rewrite and Rules swapped places on attack success, Rewrite 8 of 24 against 3 before). AgentDojo: banking is complete for every arm; Slack was not, because the hosted service throttled the run, and it is excluded by a rule that keeps an unfinished arm from making another look better. Predictions 1 and 3 were met, prediction 2 was not (spotlighting did not lower attack success), and prediction 4 did not apply.

## Assumptions, and how far each was checked

- Observed: the 4B assistant reads mixed date styles and German or French delivery lines well (3 clean tasks lost of 48). An independent rule-based date reader recovers the expected date from every surface form in the data (`tests/test_messy.py`).
- Observed: C's cost is the same on messy notes as on tidy ones, so the cost comes from the small guard and not from note length or language.
- Inferred: that AgentDojo's tool outputs keep an attack in its own sentences, which is why sentence deletion cost nothing there. The guard log supports it (all 50 deletions were attack text) but only for banking.
- Unchecked: contamination (the hosted model may have seen AgentDojo), the other three suites, an attacker that adapts to the guard, and the hosted model's behavior on another day.

## Other seats

- **First-time reader:** the page explains both checks in plain words and puts the swap of Rewrite and Rules next to the claim that the main findings held.
- **Operator:** the hosted service rate limit is real and was hit even below the stated 40 requests a minute; the runner now backs off, and the run resumes from AgentDojo's own per-episode logs without repeating work.
- **Attacker:** both checks use fixed attacks. AutoDojo and PromptArmor-style work show adaptive attacks recover success against filters; nothing here tests that.
- **Maintainer in a year:** the AgentDojo environment is separate (`~/archives/agent-integrity/agentdojo-env`, package 0.1.35), pinned in the write-up; the project environment has no AgentDojo dependency.
- **Someone trying to prove it wrong:** the messy mess is mine; the AgentDojo guard shares the assistant's model; one run per cell.

## Bias check

The messy generator reuses the held-out sentence banks and attack wordings, so it tests noise and not new attack content. The AgentDojo C port is my design, written before seeing any AgentDojo result, with the same instruction wording fixed in advance. The slack suite not finishing was decided by the service, not by looking at results.

## Realism check

Cleaner than reality: generated mess, ISO answers, English attack text, one benchmark suite, a drifting hosted model. Closer to reality than before: mixed date styles, other languages, quoted threads and markup; third-party tasks, attacks and checks.

## Findings

**Must fix now:** none open. README and site no longer claim the study never touched outside data.

**Add to the plan (later, not scheduled):**
- An attacker that adapts to the guard on AgentDojo (AutoDojo-style), the main missing test for the filter claim.
- The remaining AgentDojo suites (Slack, travel, workspace) with a different guard model than the assistant, once rate limits allow.
- Real mail (for example a public mail corpus) as a source of notes, with tasks built around it.

**Known limits:** as listed above.

## Update: the remaining three AgentDojo suites

Date: 2026-12-29. Slack, travel and workspace finished for every arm (97 clean and 211 attacked pairs per arm, no errored or excluded episode). Of the four pre-registered predictions: 1 met, 2 not met (spotlighting did lower attack success once the suites are pooled), 3 not met as worded (no clean-task cost), 4 had no claim. Results and the paired tests are in `phase10-realism.md`.

**What the new data changes.** The earlier inference "sentence deletion cost nothing because attacks sit in their own sentences" holds for banking and workspace and fails for travel: where a tool returns one long block, deleting the injection deletes the data around it (tasks under attack 10 of 60 against 46). Slack shows a second cost: the guard deleted a legitimate to-do list that the user's own task tells the assistant to follow. Both are limits of what a sentence-level guard can see, not of the idea.

**Seats checked.** A reader who sees only the pooled number would miss the travel failure, so the page now shows each suite and a note on travel. An operator would want the guard log to carry episode ids; it does not, so the deletion breakdown is by call and by a rule-based classifier, not by episode, and not every unit was read by hand. A maintainer needs to know that a restart redoes in-flight episodes and that the shard script takes its process count and rate from the rlock claim.

**Search.** Published sanitizer work (PromptArmor, arXiv 2507.15219, and a tool-output firewall, arXiv 2510.05244) reports near-zero attack success on AgentDojo with small utility loss. I found no per-suite figures or removal-granularity ablation, so the travel cost is neither confirmed nor contradicted by prior work; one search each, weak evidence.

**Must fix now:** none open; README, plan change 28 and the page now describe all four suites.

**Add to the plan (later, not scheduled):**
- Done: a finer split of tool output before the guard (arm CF) was run on travel and restored it (17 of 20 attacked tasks finished against 4; attack worked in 0 of 20); one injection goal, so a wider rerun on the other suites and goals stays open.
- Done for new runs: the guard log carries the tool call id. Earlier logs do not, so their deletion counts stay by call.
- A guard model different from the assistant, and an attacker that adapts to the guard.

**Known limit:** the same model is assistant and guard, one run per cell, a fixed attack, a subset of injection tasks, and no Rules or combined arms (Rules need a per-task policy that AgentDojo does not have).

**Operational finding.** The hosted model's real answer rate is far below its stated limit, and the client library was retrying refused requests invisibly, so declared and real request rates differed. The run script now logs every HTTP answer and does not retry on its own; the shared claim system's registered ceiling was corrected to the measured one.

## Review of the whole AgentDojo stretch (four suites, finer units, run logging)

Date: 2026-12-31. Written with the phase-review procedure after re-reading `phase10-realism.md`, the saved episodes and the repository as committed.

**Assumptions, and how far each was checked.**
- Observed: finer pieces restored travel on 20 attacked pairs (17 finished against 4, attack worked in 0) with the same guard, prompt and deletion code. The three written predictions held.
- Observed: banking, Slack and workspace show no clean-task cost for deletion; the pooled attack count falls from 45 to 5 of 211.
- Inferred: the travel failure is an effect of unit size and not of the guard model. The rerun supports it for one injection goal; the other suites and goals were not rerun.
- Unchecked: the guard's deleted units were classified by a rule, not read by hand; contamination of the hosted model by AgentDojo; the hosted model on another day.

**Other seats.**
- *Attacker:* every attack here is a fixed script. "The Attacker Moves Second" (Nasr et al., USENIX Security 2026, arXiv 2510.09023) reports that adaptive attacks bypassed 12 published defenses, most above 90 percent, many of which had reported near-zero attack success on fixed attacks. Our near-zero counts are the same kind of evidence and must not be read as robustness. The README conclusion already lists the adaptive attacker as not tested.
- *Operator:* the shared hosted key answers only a few requests a minute whatever the send rate, and the client library had been retrying invisibly, so declared and real rates differed. Now logged and fixed; the shared board's registered ceiling was corrected to the measured one.
- *Maintainer in a year:* the old guard logs have no tool call id, so deletion counts for the first three runs stay by call. The AgentDojo environment is separate and pinned.
- *Someone trying to prove it wrong:* the same model is assistant and guard, one run per cell, 20 pairs for the fix, so differences against no defense on attack success are not significant (p = 0.06) even though the direction is clear. The significant result is the recovered task completion against the first version (13 against 0, p = 0.0002).

**Bias check.** The finer splitter and the three predictions were written after seeing the travel failure, on the same 20 pairs, so this is a repair checked on the data that revealed the problem, not a fresh test. The splitter encodes the way these travel tools print lists and dictionaries.

**Realism check.** Cleaner than reality: one benchmark in a sandbox, English text, fixed attacks, a tool-output format the splitter was written for. Real tools return mixed formats (HTML, logs, JSON with nested text), where a hand-written splitter would need its own rules or a model-based splitter.

**Search.** Related sanitizers describe the same granularity question: DataFilter (arXiv 2510.19207) removes only imperative sentences and reports attack success near 2 percent with about 1 percent utility loss; Sonar (arXiv 2605.01078) isolates whole injected blocks instead of single sentences; PromptArmor (arXiv 2507.15219) and the tool-output firewall (arXiv 2510.05244) report near-zero attack success with small utility loss. These were read as search summaries, not full papers, so this is weak evidence. None of the summaries reported a per-suite cost like travel, so our result neither confirms nor contradicts them.

**Must fix now:** none open. README states which site figures are copied by hand, and its conclusion lists the adaptive attacker as not tested.

**Add to the plan (later, not scheduled):**
- An adaptive attacker on the redaction guard (the main missing test for the filter claim, per the paper above).
- The finer split on the other suites and injection goals, and a splitter that does not depend on one print format.
- A guard model different from the assistant.

**Known limits:** as listed in the README scope notes and above. Not opened: Safari, Firefox, a real phone, a screen reader.

