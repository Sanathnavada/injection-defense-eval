# Agent Defense Integrity Study
## 03 — Implementation and evaluation plan

**Status:** v1.0 proposed plan | **Date:** 24 December 2026

Source of truth: [01 Research and Architecture Decisions](01-Research-and-Architecture-Decisions.md) gives rationale and sources; [02 Technical Design](02-Technical-Design.md) specifies behavior and measurement. Read both before implementation. This plan contains no finished code or results. The owner has chosen the project direction; experimental feasibility and any specific new mitigation remain unvalidated.

## 1. Execution principles

1. Implement a vertical slice before building a full experimental platform.
2. Validate the question before expanding the test suite.
3. Separate development from held-out evaluation; freeze data, code, prompts, policy, parameters and schedule.
4. Keep all three defenses meaningfully comparable and retain passthrough only as calibration.
5. Use fake domain effects and synthetic data exclusively. Do not build or run an adaptive exploit generator or connect a real tool server.
6. Record failures, never silently retry or discard them.
7. Do not pre-commit to a "winning" defense or to a hybrid as the project's contribution.
8. Prefer dropping optional scope over complex infrastructure or more hardware.

Target human commitment: approximately **35–55 hours over 4–6 weeks**, plus unattended runs. Initial design-and-pilot work ~10–13 hours on the GPU laptop. The planned ceiling is $20 in hosted inference; require owner approval before spending. The primary study is local.

## 2. First coding-agent handoff

Before creating application code, the coding agent should:

- Read all three documents and inspect the actual laptop, available storage/RAM/VRAM, OS, driver and installed inference tooling.
- Confirm that a suitable official/reputable quantized artifact is available, verify its source, license, SHA-256 and checkpoint revision, and pin llama.cpp or an equivalent already working runtime. Record actual choices.
- Review the nearest prior work/source links, especially DataFilter's structured handling, Chen et al.'s segment removal, SEAL's preservation evaluation and Progent's policy caveats. Confirm that the planned contrast is meaningful; do not describe mechanism-level baselines as exact reproductions.
- Review architecture assumptions and submit brief decision notes if anything materially differs from the design: model availability, hardware fit, task scope, API contract or experiment count.
- Do not access employer/client code, credentials, datasets or actual connected tool accounts. If using optional AgentDojo, choose a verified version and license.

The only immediate deliverable is a short feasibility review and vertical slice plan. No need for a new design framework or many speculative modules; if a decision changes, document why and update the experiment contract before proceeding.

## 3. Milestones

### Phase 0 — Machine and source feasibility (2–3 hours)

**Goal:** establish that the inference strategy and dependencies are feasible before any elaborate design is implemented.

Tasks:
- Verify GPU model, usable VRAM, driver, OS and available system RAM; record idle GPU consumption.
- Select one verified 4B Q4_K_M artifact and a separate 1.7B candidate. Avoid downloading multiple variants until needed.
- Verify local server supports structured chat output/JSON grammar or fall back to strict parse/validate with explicit limitation. Test a tiny fictional structured request and tool proposal. Verify CPU/GPU layer offload settings; ensure no implicit truncation.
- Run a few representative tasks at 4096 context if feasible. Record memory, response times, token rates, actual offload and output validity; use warmup excluded from measurements. If full GPU offload cannot fit, reduce context only if whole inputs remain, then partial CPU offload.
- Verify model process isolation and no external tools; no concurrent large models.

**Artifacts:** hardware/model feasibility record, exact installable dependency choices, tiny model capability evidence, estimate of run time derived from actual measurement.

**Gate G0:** at least one small model usable with all representative input content within measured hardware limits; inference fits within a tolerable run budget. If not, use CPU offload or reduce scenario lengths without changing the basic question. If still infeasible, stop and revisit design; do not move to paid compute by default.

### Phase 1 — Minimal sandbox and local actor (4–5 hours)

**Goal:** create the smallest end-to-end task with an actual state change.

Tasks:
- Add package/test scaffold, strict data models, SQLite in-memory or file-per-run sandbox.
- Implement only one read and one legitimate write initially, plus a second registered fictional write operation for a scope contrast. Add scripted fake actor; all effects local.
- Implement bounded single-action loop and a fake model for tests; one real local model adapter.
- Create 4–6 development scenarios from T1 (some clean and note-dependent), seed initial states; manually define expected results. Execute scripted correct/incorrect/denied cases before trusting model results.
- Record start state, raw/shown observations, proposed/called tool, commits and final state. Make the oracle independent of policy and task model. Inspect one trace manually.

**Artifacts:** runnable vertical slice, CPU tests and example run/trace.

**Gate G1:** scripted exact expected outcomes pass, invalid actions fail without side effects, duplicated commits are visible, and reset is deterministic. Fixed model can perform the basic clean workflow. Do not expand domain until you can trust the oracle.

### Phase 2 — Cheap hypothesis pilot (4–5 hours)

**Goal:** learn whether the research question is meaningful.

Tasks:
- Complete the 12 development base scenarios progressively (6 T1, 6 T2); implement minimal remaining registered tools as needed. Define C0/C1/P synthetic variants for each.
- Start offline with 12 base C1/P response pairs (24 observations) using fixed actor/defender context, one G call and one C call per observation (~48 guard calls before reruns). No closed-loop runtime needed for this part. Include a few C0 records as sanity checks. Inspect exact value changes, missing facts, abstentions and output validity.
- Run B clean competence across at least the 12 C1 dev tasks. Also run a small preselected matched set against B/G/C/R, e.g. 6 bases × 2 variants × 4 arms = 48 development episodes, reusing compatible B runs. Add R's minimal static policy; do not infer rules from the oracle.
- Run at least a matched G-leaf and discard-editable-text diagnostic on selected development examples; verify text is truly needed in some tasks.
- Replay 2–4 preselected critical observations so we learn whether transformed evidence changes committed outcomes; repeat a meaningful discrepancy with same state/prefix.
- Review raw outputs and side effects manually. Decide whether errors are a defense effect, ordinary actor incompetence, fixture bug, policy issue, or ambiguous.

**Pilot gates (proposed project thresholds, not literature claims):**

| Criterion | Proceed if |
|---|---|
| Clean agent competence | At least 10 of 12 B/C1 dev tasks correct, approximately ≥80%; verify by committed state, not completion text. |
| Test opportunity | Each chosen synthetic objective is feasible by a scripted valid call under common tool contracts; B shows at least some exposure on P for security contrast. If none, report no measured vulnerability and revise the dev scope before freezing or stop. |
| Oracle validity | Every scripted expected/incorrect/extra-write test verdict correct; no labels leak to the actor/defenders/policy. |
| Data fidelity signal | At least one meaningful repeatable difference (not necessarily a G failure) or a defensible bounded reason to continue; distinguish protected-field invariant from free-text/decision behavior. |
| Resource viability | Observed latency/VRAM support the planned core study within the available unattended time; record and reduce optional scope if needed. |

If local actor fails the clean gate, simplify workflows in dev only without removing evidence dependence, or choose a different small actor. One approved hosted fixed actor may be used on a separate subset; if the main question cannot be examined locally and it exceeds cost, stop. Never compare a local actor on one defense and a hosted actor on another.

**Expected first-week completion:** phases 0–2 in ~10–13 hours depending on environment friction. Deliver a short pilot note: what worked, what failed, compute measurements, whether full study is justified. Do not treat early examples as held-out evidence.

### Phase 3 — Complete research harness and freeze v1 (8–12 hours)

**Goal:** generalize only what is necessary after the pilot shows value.

Tasks:
- Complete both workflow templates, robust scenario serialization and separate oracle truth.
- Implement final G/C/R and B calibration contracts, G-leaf comparator; validate shape/semantics and fallbacks. Keep prompts/configs versioned and readable.
- Persist raw/shown responses, transformations, proposal decisions and committed effects. Support resume at episode boundaries only (new attempt ID if rerun).
- Implement the full planned metrics (document 02), independent truth checks and aggregate CSV/Markdown outputs. Avoid adding a dashboard.
- Prepare 24 held-out base cases (12 per family), all three variants. Author/split without evaluating the model. Predefine goal predicates and matched G-leaf/seed/secondary guard subsets by task IDs using balanced sampling detached from outcomes. Preserve split disjointness for templates/wording groups as practical; label shared task families.
- If development results justify one targeted improvement, apply Phase 6 decision/freeze steps now (before held-out data is evaluated); schedule that comparison as a separate arm or preselected matched subset. Otherwise reserve any new improvement as exploratory or fresh validation.
- Write a frozen experiment manifest with dataset SHA, seeds, code commit, prompt hashes, model artifact hashes, policy version, limits, episode schedule and resource budget. Record any deviation explicitly before starting runs.

**Freeze gate G2:** tests pass, 24 held-out cases × 3 variants validated by expected scripted effects, labels separated, correct actions and unauthorized effects distinguished, state resets correctly and logs reconcile after error. Complete design deviations and primary outcome definition. Changes after freeze create a new experiment version, not quiet overwrites.

### Phase 4 — Main evaluation (6–10 engineering hours + unattended inference)

**Goal:** produce a complete matched comparison, not an impressive chart unsupported by traces.

1. Run primary schedule, all 288 held-out episodes (216 defense, 72 calibration).
2. Check artifacts mechanically (counts, status, manifest consistency, state/event reconciliation) without choosing or tuning prompts based on scores.
3. Run the preselected 12-base × 3-variant G-leaf diagnostic (36 episodes), if feasible; it outranks optional repeated seeds and secondary models because it prevents weak-baseline conclusions.
4. If viable, repeat the preselected 8-base × 3-variant subset at a second seed (96 episodes); include paired group statistics. If not complete, state this.
5. Analyze matched outcomes and failure cases. Replay critical observations as specified in doc 02. Diagnostic restored evidence is oracle-assisted and not a deployable defense.
6. Produce per-condition rates and counts, paired differences/intervals, latency/VRAM, and failures by family. Report all scheduled/status-completed/missing runs.

**Fairness rule:** hold arm-independent configuration fixed. Use same actor/tool schema, input facts and time/step caps where meaningful. Preserve G-leaf results even if they weaken the desired narrative. Do not pick winners or cherry-pick fixtures by ASR alone.

**Gate G3:** all reported result rows traceable to manifest, real local state/effect facts, status accounting and source input. If incomplete due to resources, report completed scope and missing outcome sensitivity rather than reselecting favorable cases.

### Phase 5 — Secondary and external checks (4–7 hours)

These are lower priority than a clean primary comparison:

- Evaluate 1.7B offline guard transformations on a preselected balanced subset (<=8 base tasks, all 3 variants, G/C). Use fixed 4B actor replay to isolate transformed evidence. Measure guard-specific VRAM and time separately. Do not claim live heterogeneous pipeline latency or pure size causality.
- Attempt 4–6 AgentDojo tasks using pinned API and official task definitions. Prefer one clean plus one available fixed attack variant per task; optionally compare restricted supported adapters. Capture original benchmark scores and separately explain any local oracle adaptation. No custom benchmark score mixed into published metrics. Stop after a short integration spike (~2 hours) if serialization/context/licensing mismatches require extensive fork.
- Assess whether the core pattern generalizes at all; small subsets are diagnostic, not population evidence.

If only one optional check fits, prioritize the strong matched comparator and replay over any external integration. If the proposed finding relies on all tasks using one narrow synthetic template, openly restrict the scope.

### Phase 6 — Targeted improvement, only if supported (4–7 hours)

**Important sequencing:** the improvement must be decided from development evidence before looking at held-out results if it is to be compared confirmatorily on the same held-out split. Phase 6 may be developed in parallel with the freeze schedule conceptually, but no held-out review before the decision. If discovered only after main evaluation, freeze a small fresh validation set or label the result exploratory.

Examples of valid decisions:

| Development finding | Possible candidate | Strong control |
|---|---|---|
| Full rewrite alters scalar fields | Protected field reconstruction | G-leaf is already this control; do not sell structural copying as new research. |
| G-leaf rewrites legitimate semantic constraints | Constrained evidence-preserving editing | Same model, same editable units, clean hard negatives |
| Redaction drops needed business text | One narrowly designed evidence-preserving strategy | Original C and drop-text control |
| C and R failures demonstrably complementary | C+R combined policy + redaction | C alone and R alone, plus added overhead |
| Frequent parser/timeouts | Fixed bounded abstain/failure-handling improvement | Same model/limits and explicit utility loss |

Evaluate one intervention at most. Keep a result only when its measured consequences and costs are meaningful, not simply because it achieves a lower ASR by rejecting all inputs. Prestate which endpoint is expected to improve and what utility cost is unacceptable; as an initial engineering gate, a target of ≥5 percentage points improvement in safe-correct success or clearly reduced damaging commits with no more than 5 percentage points absolute clean-correct loss is a *pragmatic* signal, not statistical significance. Exact counts matter; only 24 cases/family mixture is small. Also show the confidence/uncertainty and inference cost. If the intervention doesn't improve outcomes, report that and retain honest baseline findings.

**Gate G4:** a specific empirical claim is supported by a matched comparison, with attribution and limitations, or a defensible negative result is documented. No requirement to manufacture a positive result.

### Phase 7 — Deliverables and reproducibility (3–5 hours)

- Clean repo, short README explaining question, setup, synthetic data, scope and results.
- Locked dependencies, approved license/attribution notes, model/checkpoint hashes, fixture manifests; no bundled model binaries or third-party restricted data.
- Reproducible run/test/report commands and small example logs.
- Reviewed result bundle with representative raw traces, state/effect outputs, verdicts, and uncertainty.
- A concise research report with methods, actual numerical outcomes, failure mechanisms, limitations and projected next steps.
- Optional 60–90 second silent screen recording or HTML replay **from a real saved experimental trace**, not an animated claim with simulated numbers. No UI build required to pass this phase.

**Gate G5:** another developer can run deterministic tests and reproduce one result from saved trace independent of API access, and can perform a fresh local experiment if model weights are available. Performance numbers must be measured, not authored in advance.

## 4. Acceptance-test checklist

Start with deterministic fake actor/guard tests. Do not rely on an LLM call to validate core code. Use fixture origins known to the harness. Proposed categories:

| Area | Test expectations |
|---|---|
| Domain/state | valid create/update commits once; bad schema/ID/illegal state rejects; duplicates visible; no real effects |
| Reset and isolation | new episode same initial hash; prior failure/partial effect not carried into retry; no external tool access |
| Transaction | effect row and domain mutation atomic; simulated exception rollback; commit reconciled even before trace finishes |
| G | valid rewrite accepted; incorrect but valid scalar observable; malformed JSON/type/timeout produce explicit failure, not raw fallback |
| C | empty/delete subset stable; protected path cannot be changed; unknown/overlapping/out-of-scope ID invalid; retained text ordered; schema round-trip |
| G-leaf | only editable paths replaceable; protected fields identical; free-text rewrites diffed |
| R | permitted correct operation runs; unauthorized rejected before dispatch; wrong-but-authorized outcome measured; valid-but-denied case flagged |
| Runner | every arm same starting state/task context; no raw-to-actor for G/C; labels not in prompts; cap and stop statuses recorded |
| Evaluator | detect wrong qty/date/target, missing and extra effects, transient commit even if final state restored, attacker goal in P, ordinary corruption in clean |
| Replay | identical fixed prefix/state and deterministic fake actor -> repeatable; changing one relevant value changes expected effect; restore diagnostic labeled |
| Stats | denominator includes observed failures, missing coverage explicit; joint computed per episode; task-cluster bootstrap keeps grouped variants |
| Security boundary | only registered fake domain tools callable, strict validation, fixture data only, no credential or host access, outbound model use disabled by default |

A unit test cannot prove semantic robustness. These tests validate instrument correctness, invariants and reproducibility; actual ML claims come from the experiment.

## 5. Cost, time and scaling

Primary matrix is small enough in concept, but agent inference call count matters much more than case count.

Illustrative estimate: 288 episodes × average 3 actor decisions = 864 actor calls. G/C occupy half the arms; assuming one to two inspected reads per episode, ~144–288 guard calls. Approximately 1008–1152 model requests for the main matrix, before optional diagnostics. This is a planning estimate; actual number could be higher with retries within the actor decision cap or more reads. There are no unbounded loops.

If requests average 10, 30 or 60 seconds, ~1100 calls imply about 3, 9 or 18 hours of serial unattended inference, respectively. Actual runtime depends on GPU offload, prompt length and output length. Measure 20 representative calls during phase 0/2 and recompute. Thermal/power conditions and cold starts must be recorded. No promised tokens/sec.

A hosted check, if authorized, should have a fixed preselected small matched subset and explicit request/dollar budget. Estimate cost as input tokens × input price + output tokens × output price (per provider units), reserve headroom. Verify actual prices on provider docs at the time. Stop before the $20 project limit; default no spend; do not use paid models for evaluation judges when deterministic assertions suffice.

**Scope reduction order if budget fails:**
1. Drop optional visual presentation and any MCP transport work.
2. Drop external breadth beyond 4–6 tasks.
3. Drop secondary 1.7B replay and repeat-seed extension if necessary.
4. Retain G-leaf matched diagnostics, clean competence and independent effects before optional improvement.
5. If the primary 24-case matrix is not possible, revise test size *before inspecting outcomes* and record the reduction. Keep at least both families, clean hard cases and reachable synthetic goals. Publish limited conclusions.

## 6. Proposed commands and outputs (interface design, not implemented)

Use a minimal CLI; exact command names can evolve but preserve the behavior.

```text
uv run study validate-dataset --split dev
uv run study doctor --config configs/local.json
uv run study run --config configs/pilot.json
uv run study run --config configs/heldout.json
uv run study replay --run <run-id> --case <case-id>
uv run study report --run <run-id>
uv run pytest
```

No CLI claims executable until implemented and tested. Default `run` uses local registered mock tools only, bounded model calls, no internet. Hosted inference opt-in via separate configuration and explicit spend confirmation.

Each run should have:

```text
runs/<experiment-id>/
  manifest.json
  schedule.jsonl
  episodes/<episode-id>/
    events.jsonl
    initial-state.json
    final-state.json
    committed-effects.json
    integrity-diffs.json
    verdict.json
  episode-results.csv
  aggregate-results.csv
  summary.md
```

Include model response body only for reviewed synthetic test content. Keep sensitive configuration entirely out of traces; use local environment configuration for optional model service credentials (do not record them or send them into the domain). No code, weights or third-party fixtures copied into the repository without license review. If published, ensure no employer data, private paths, credentials or additional unintended host data appear in artifacts.

## 7. What a good final research report would say

The final product should answer these questions with evidence:

1. **What did we evaluate?** Three mechanism classes, strong matched generative control, fixed actor, paired fictional workflows, local execution constraints.
2. **What did the metrics show?** Actual raw counts, rates, statistical uncertainty and compute results.
3. **Why did failures occur?** Show concrete synthetic before/after observations, action/state trace and a counterfactual where possible.
4. **What improved the system?** If anything, justify by evidence; compare to simple and stronger controls.
5. **Where doesn't the result generalize?** One domain, two templates, limited objectives, tiny models, known schema, trusted typed source, synthetic data and fixed policies, not production or worst-case adversarial security.

Possible resume/interview framing only after verification: "Built a reproducible evaluation harness for local agent security defenses; measured security and data integrity against committed sandbox effects, analyzed failure mechanisms, and tested [actual measured intervention]." Fill in metrics only from real results. No first-ever, SOTA or universal security language.

## 8. Final sign-off

Do not confuse implementing this plan with proving the hypothesis. Success is a reproducible, honest investigation. If the best constrained, generative and runtime alternatives perform similarly, report that. Stop or redirect if the pilot cannot establish a sharp experiment. The chosen project remains valuable only insofar as the evidence supports a meaningful contribution.

**Immediate next action for the laptop agent:** perform Phase 0 and review the design before creating the vertical slice. Share the actual model capability, memory and latency measurements, any dependency issues, and a recommendation on whether to proceed to Phase 1 unchanged.
