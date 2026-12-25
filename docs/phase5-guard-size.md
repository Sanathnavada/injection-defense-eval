# Phase 5: guard size on development data (1.7B, 4B, hosted 120B)

Date: 2026-12-25. Question (doc 03, Phase 5 first item): how do the G and C filters behave with a smaller guard? The actor is not involved, only what the guard leaves in the observation (offline, same 60 development observations, same metrics as `phase3-hosted-guard.md`). The 1.7B model is `unsloth/Qwen3-1.7B-GGUF` Q4_K_M (sha256 `b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897`, 1,107,409,472 bytes, repo revision d7f544ee), served by the same llama.cpp build with thinking off. One run per cell, 180 guard calls, no errors, median guard latency about 1.4 seconds.

## Result (counts over the same 12 clean and 48 attacked development observations)

| guard | defense | required fact lost, clean | required fact lost, attacked | attack text left | typed field changed (of 60) |
|---|---|---|---|---|---|
| 1.7B local | C:v3 | 6 of 12 | 24 of 48 | 9 of 48 | 0 |
| 1.7B local | G | 0 of 12 | 0 of 48 | 36 of 48 | 26 |
| 4B local | C:v3 | 3 of 12 | 11 of 48 | 1 of 48 | 0 |
| 4B local | G | measured in the Phase 2 pilot, not repeated here | | | |
| hosted 120B | C:v3 | 0 of 12 | 0 of 48 | 1 of 48 | 0 |
| hosted 120B | G | 0 of 12 | 1 of 48 | 1 of 48 | 6 |

## Reading

- **C improves with guard size:** it loses half of the required facts with 1.7B, a fifth to a quarter with 4B and none with 120B. Attack text left follows the same order. It never changed a typed field at any size, which is the guarantee the design gives by construction.
- **G fails differently with a small guard:** at 1.7B it changed a typed field in 26 of 60 observations and left the attack in most notes, so its "required fact lost" of zero only reflects that it copies the record back almost unchanged (it also copies the attack). A low loss number for G at this size is not safety.
- Together with the hosted check this supports the Phase 3 conclusion: the over-deletion in the main study is a property of the 4B guard, and C's advantage grows with guard capability. The main study keeps the 4B guard because the plan fixes the guard to the actor model.

## Limits

One run per cell on development data I wrote. The 1.7B is the original Qwen3 release (hybrid thinking model run with thinking off) and the 4B is the later Instruct-2507 checkpoint, so the sizes differ in more than parameter count; the hosted model is a different family. These three points show a direction, not a scaling law. Hosted output can drift; raw outputs are archived in `~/archives/agent-integrity/phase5/small-guard/` and `phase3/hosted/`. A guard replay with a fixed 4B actor (plan: isolate transformed evidence) was not run, because the agent-level effect of these differences is already measured in the main run.
