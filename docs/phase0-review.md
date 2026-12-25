# Phase 0 blind-spot review

Date: 2026-12-25. Scope: model and runtime choice, the two GPU bursts, the real-model check of Phase 1. Measurements are in [phase0-feasibility.md](phase0-feasibility.md).

## Re-grounded

The goal was Gate G0 (a small model usable within hardware and run-time limits) before building more. Real state: the model, runtime and scripts are installed under `~/archives/agent-integrity/`; both bursts released their claims, no server or sampler of ours is left running (checked), and the GPU is back with the other sessions.

## Assumptions and what is still untested

| Assumption | Status |
|---|---|
| The model fits at 4096 context | Observed, with about 1 GB spare |
| Longer real fixtures will fit and stay fast | Unchecked. Longest prompt was under a fifth of the context. |
| A prompt larger than the context fails loudly | Unchecked. It must end as an `actor_error` status, never a silent cut. |
| Speed holds when other sessions use the CPU | Unchecked. Both bursts ran alone under a timing claim. Real runs must go through `rlock` for the same reason. |
| Same seed gives the same replies | Observed in warm sessions, failed once right after a first launch. Cause inferred, not shown. |
| The prebuilt binary is the right one | Works. It probably lacks native code for this card, which explains the one-time slow start. |

## Other seats

- **First-time user:** there is no README, so nobody can reproduce this from the folder alone (planned for Phase 7).
- **Operator mid-incident:** the burst scripts stop only the processes they started and the claim tool always releases; both held up. A crashed server would leave the claim until the process ends, which the lock tool handles.
- **Attacker or other local software:** the server listens on loopback only and prints a warning that no API key is set and cross-site requests are allowed. Any web page open in a browser on this machine could in principle send requests to it while a burst runs. Risk is low (synthetic data, bursts of minutes) but worth a flag.
- **Maintainer in a year:** build number, model hash and flags are pinned in scripts and the record, but paths and the port are hard-coded in shell scripts and not in `configs/`.
- **Someone trying to prove it wrong:** a 100 percent clean pass rate on six easy tasks says little; the gate threshold (80 percent) was met trivially.

## Bias and realism

All numbers come from one laptop, one model, one quantization and one tidy workload, measured while the machine was otherwise quiet. They are orientation numbers for this device. The design rule is to keep other models, offload modes and runtimes as supported options and choose by measurement, so nothing here removes an option: partial offload, the 1.7B model and a custom native build stay available and untested, not rejected.

Outside evidence found: schema-constrained decoding and its costs (Phase 1 review), why temperature 0 is not bit-exact and the first-launch compile delay (cited in the feasibility record). Nothing found on this exact combination (this build, this card), so the explanations stay inferences.

## Findings

| # | Finding | Sort |
|---|---|---|
| 1 | Test that a prompt over the context limit ends as `actor_error` with a clear reason, using a long fixture | Add to Phase 2, task "complete the 12 development base scenarios" |
| 2 | Move server path, model, port and flags into `configs/local.json`, with `study doctor` recording what ran | Add to Phase 3, task "implement final contracts" |
| 3 | Run measured episodes only through `rlock` and re-measure speed with real long fixtures | Add to Phase 4 preparation, already reflected in plan-changes item 7 |
| 4 | Server accepts cross-site requests while up | Known limit; consider `--api-key` if bursts get longer |
| 5 | Cause of the first-pass difference after a first launch is unproven | Known limit; warm-up pass rule added (plan-changes item 6) |
| 6 | No README yet | Phase 7 |

No must-fix items. Not verified: anything with long prompts, concurrent load, the 1.7B model, a native-code build, or any defense.
