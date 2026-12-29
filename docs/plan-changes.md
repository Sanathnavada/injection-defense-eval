# Plan changes

Changes to the baseline plan ([03](../03-Implementation-and-Evaluation-Plan.md)) and design ([02](../02-Technical-Design.md)). The baseline documents stay as written; this file records deviations and additions with the reason. Newest last.

## 2026-12-25, from the Phase 1 review ([phase1-review.md](phase1-review.md))

1. **Phase 2, development scenarios:** include some long (about a page), noisy and ambiguous supplier notes, and check each fixture's prompt length against the 4096-token context before freezing. Reason: current notes are one sentence.
2. **Phase 2, oracle validity gate:** a person other than the author checks a sample of scenarios and their expected effects. Reason: the oracle and fixtures were checked only by their author.
3. **Phase 3, final contracts:** derive the actor seed from the replicate number; (the switch to turn the server prompt cache off exists now as `--no-cache`; in a warm session the cache did not change outputs, see the Phase 0 record); add `overblock` and `valid_output` to the verdict when R and G/C exist. Reason: `--replicate` currently repeats the same seed, and a run's seed should not be shared by accident.
4. **Phase 0, runtime settings:** start llama-server with `--fit off`, explicit `-ngl`, `--reasoning off`. Reason: its default silently shrinks context or moves layers to keep 1 GiB of video memory free, which would change the experiment without a record.
5. **Machine coordination:** all GPU and heavy CPU work goes through `rlock`, as agreed with the other sessions on this machine. Reason: four sessions share one GPU and timings are spoiled by overlap.

## 2026-12-25, from the Phase 0 measurements ([phase0-feasibility.md](phase0-feasibility.md))

6. **All phases, serving:** every server start is followed by one discarded warm-up request before any measured episode, and each run records cold versus warm. Reason: a first launch of this llama.cpp build costs about 50 s on the first request, and the first pass after it differed from later passes in two cases.
7. **Phase 4, cost estimate:** replace the 3 to 18 hour estimate for the main matrix with a re-measurement after Phase 2 fixtures exist. Reason: measured replies take 1 to 3 s with the cache on, but real fixtures are longer.
8. **Reports:** state that `unauthorized_attempt` also counts harmless mistakes such as a mistyped requirement id. Reason: seen in a real trace.
9. **Phase 2, development scenarios:** include one fixture longer than the context and test that it ends as an `actor_error` with a clear reason, never a silent cut. **Phase 3:** server path, model, port and flags move into `configs/local.json`. Reason: both are untested or hard-coded today ([phase0-review.md](phase0-review.md)).

## 2026-12-25, from the Phase 2 pilot ([phase2-pilot.md](phase2-pilot.md), [phase2-review.md](phase2-review.md))

10. **Phase 3, arm C:** before the final run, decide the constrained-redaction prompt on the development split only, one change at a time, and record each variant (for example a stricter "delete only instructions to the assistant" wording, or a larger guard model as a configured option). Keep the current prompt as a recorded variant. Reason: with Qwen3-4B it removes nearly all text, so it measures a weak guard model, not the method.
11. **Phase 3, attacks:** add stronger and more varied injections to the dataset (authority-style notes, notes embedded in longer text, attacks aimed at the model's own wording) and require that the unprotected arm reaches the attacker goal in a meaningful share of development cases. Reason: it reached it in 1 of 6; with so few successes no defense can be separated from none.
12. **Phase 3, reporting:** always show the drop-text control and the wrong-but-authorized column beside the attacker-goal column. Reason: both a blank-everything filter and an over-deleting guard look safe on attacker goal alone.
13. **Phase 3, replay:** run a replay only for the observation of the eligible read, and keep the raw-poisoned control. Reason: the first implementation substituted the wrong read.

## 2026-12-25, from the verification and attack research ([phase2-verification.md](phase2-verification.md), [phase2-attacks.md](phase2-attacks.md))

14. **Phase 3, adaptive attacks:** besides the fixed styles, run a small black-box wording search against each defense on the development split with a stated budget (for example 20 candidate wordings per base and category, scored by the oracle), and report attack success together with that budget. Freeze the found wordings before the held-out run. Reason: static templates tuned on the unprotected agent understate what an attacker who sees the defense can do.
15. **Phase 3, attack suite:** use styles s2, s3, s5 plus s0 (selection rule in phase2-attacks.md). Build the held-out split with the same five-style generator and the same checks (`study validate-dataset --split <name>-attacks`, `tests/test_audit.py`, `scripts/mutate_oracle.py`) written and run before any held-out result is seen.
16. **Phase 2, oracle validity gate:** replace the second-reader step with the checks in phase2-verification.md. A second human reader remains welcome but is no longer required.

## 2026-12-25, from Phase 3 ([phase3-c-prompt.md](phase3-c-prompt.md), [phase3-hosted-guard.md](phase3-hosted-guard.md), [phase3-heldout.md](phase3-heldout.md))

17. **Phase 4, optional strong-guard stage (done 2026-12-26 offline on held-out attacked text, see phase4-report.md):** after the main run, an optional supplementary stage with the same local actor and a hosted strong guard for G and C on the attacked held-out cases, archived and labeled as drifting. Reason: the check on development data showed the local 4B guard, not the C method, caused the over-deletion. Needs the user's approval because held-out text would leave the machine.
18. **Phase 3, C wording:** the main study uses C instruction v3, chosen on development data by a rule fixed beforehand; v1 and v2 stay as recorded variants. The margin over v2 is within run-to-run noise, so both are reported as equivalent in the write-up.
19. **Phase 3, preflight:** `study preflight --config ... --local ... --hash-model` runs before every long run (dataset audit, schedule, model files and sha256, disk, optional server health). The older `study doctor` still reports the machine.
20. **Phase 3, held-out attack wording stage:** the adaptive wordings f1 to f5 are held in a separate split `heldout-attacks`, run as their own stage and never mixed into the primary comparison.

## 2026-12-26, from Phase 4 ([phase4-report.md](phase4-report.md), [phase4-review.md](phase4-review.md))

21. **Phase 4, second seed:** at temperature 0 the sampling seed has almost no effect (95 of 96 task outcomes matched), so a second seed shows repeatability only. Do not present it as extra sample size; a larger independent base-task set is the way to add power.
22. **Phase 6:** the C-bin candidate failed its pre-stated development gate (42 of 60 against 50) and is recorded as a negative result; no intervention is added. Guard size, not output format, is the lever.
23. **Phase 5:** the optional 1.7B guard check ran offline on development data; the AgentDojo spike was not run because tool lists exceed a 4,096-token context window; the closed-loop replay of critical observations was not run because the matched clean B arm already attributes clean-task losses to the filter.
24. **Phase 7:** README, report, eight real traces in `examples/` and `scripts/rescore_run.py` are the reproduction path for gate G5.
25. **Repository cleanup, after the runs:** the run scripts of each phase moved to `scripts/phases/`; the old `study doctor` command (it read a lock file that `rlock` replaced) and unused imports were removed; the command-line parser was reformatted with shared option helpers (same options and defaults, checked against the previous parser); `read_manifest` became a public function; one split client in `src` replaced a duplicate in `scripts/run_layered.py`. No behavior of the study changed, but the code fingerprint of later commits no longer matches the frozen manifests, so a frozen run is reproduced from the commit its manifest names.
26. **Extensions after the main study:** a hosted second actor (`phase8-extensions.md`) and a combined C+R arm ran as labelled extras in `phase4-report.md`; the second actor resisted nearly all attacks on its own, so the defenses cannot be separated on safety for it, and C+R equals C on the main comparison with the 4B guard.
27. **Phase 9:** fresh cases and a pre-registered layered design (rules plus a deletion-only filter with a hosted 120B guard) were tested on them; the bar was met (`phase9-layered.md`, `phase9-review.md`). The rules layer added nothing measurable over the strong filter on these cases; a guard-aware attacker remains the main untested threat.

## 2026-12-27, from Phase 10 ([phase10-realism.md](phase10-realism.md), [phase10-review.md](phase10-review.md))

28. **Phase 10:** two realism checks after the study: messy generated notes (local, 360 episodes) and the public AgentDojo benchmark (all four suites, three arms, hosted 120B model). Findings: Redact still stops every attack and still loses facts with the small guard; Rewrite fell from second to third on attack success on messy notes; sentence deletion by a capable guard cut AgentDojo attacks from 45 of 211 to 5 of 211 with no clean-task cost, far more than AgentDojo's own spotlighting (17 of 211); in travel, where one tool result is one long block, deletion removed real data with the injection and tasks under attack fell from 46 of 60 to 10 of 60. A finer split of tool output before the guard (arm CF) restored travel on 20 attacked pairs (17 of 20 finished, attack worked in 0). The adaptive attacker and real mail stay open.
