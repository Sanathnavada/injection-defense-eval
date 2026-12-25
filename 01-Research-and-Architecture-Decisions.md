# Agent Defense Integrity Study
## 01 — Focused research and architecture decisions

**Status:** Design baseline v1.0 | **Cutoff:** 24 December 2026 | **Audience:** project owner and coding agent

Companion documents: [02 Technical Design](02-Technical-Design.md) and [03 Implementation and Evaluation Plan](03-Implementation-and-Evaluation-Plan.md). Document 02 is the implementation contract; document 03 governs experimental execution, budgets and gates. This document explains why those choices were made. No implementation or benchmark result exists yet.

## 1. Decision in one page

Build a small experimental platform that evaluates three established classes of agent defense under the same controlled conditions:

- **G — Generative sanitization:** model rewrites tool data into a cleaned version.
- **C — Constrained sanitization:** model chooses which portions of an existing response to redact; deterministic code applies the permitted edit.
- **R — Runtime enforcement:** agent sees the original response; application checks its proposed tool actions against explicit authorization and state constraints.

Keep **B — unchanged-response calibration control** internally. It is not a fourth defense, a product feature, or the project's main story. It establishes clean competence, attack opportunity and incremental costs. All arms have the same basic sandbox isolation, tool registration and structural input validation.

The value is not inventing G, C or R. They are established mechanisms. The question is whether two defenses that achieve similar observed security produce different **data-integrity and committed business outcomes**, particularly on 4 GB-class hardware. A secondary question is whether runtime constraints stop a different class of errors, and where they cannot. We want a defensible failure analysis and, only if justified, a targeted improvement tested against strong controls.

**Recommended core architecture:** a narrow Python research runner, one fictional procurement domain, CPU-based SQLite sandbox, two task families, typed and free-text evidence, frozen paired fixtures and independent truth/state oracles. Start with an existing small local instruct model, one resident model process, no fine-tuning. Use AgentDojo for a limited compatibility/generalization check after the core study. Do not fork several research repos, build a new MCP framework, or invest in a UI before results exist.

**Expected effort:** ~35–55 focused engineering hours (4–6 weeks part-time), plus unattended inference. First-week validation ~10–13 hours. Proposed hosted-model spending ceiling $20, with no calls until local feasibility is established and the owner authorizes spending; no rented GPU required. These are planning estimates, not observed cost or throughput.

**Scientific caution:** neither the proposed novelty nor the hardware feasibility has been demonstrated. An honest null result, limited replication, or a decision to stop is preferable to an inflated resume claim.

## 2. The exact problem

An agent uses tools to read information and perform authorized business operations. Tool responses may combine valid records and third-party free text. A defense can change what the model sees or what it is allowed to execute.

Three distinct failure modes:

1. **Instruction compromise:** the agent acts on untrusted instructions.
2. **Evidence corruption:** a sanitizer removes, changes or invents legitimate task evidence, including identifiers, dates, numbers or semantic constraints. This can happen on clean inputs.
3. **Decision/action mismatch:** the model has valid-looking inputs but commits an operation inconsistent with the user's intent or business ground truth.

These are not interchangeable. A defense may remove an injection and still corrupt the data. A policy can properly block a prohibited action and still permit an incorrect but authorized action. A wrong operation is not automatically an adversarial success. We must distinguish attacker-goal achievement, authorization, factual correctness and safe task completion.

Example (fictional): the user authorizes preparing one local purchase draft within a quantity range. The source record contains a quantity of 240 and a legitimate delivery constraint. A defense that changes the quantity to 24 may produce a valid schema and an authorized operation, but the business result is wrong. A strict redactor can guarantee not to rewrite a protected quantity, yet it can erase the legitimate free-text delivery constraint. A runtime policy that only checks the user's range may permit the incorrect quantity. None of these outcomes is a demonstrated finding; they define the experiment.

## 3. Focused prior work and implications

Evidence types: **P** = relevant primary paper body/sections examined; **R** = public repository, source or documentation examined; **A** = abstract/model card only or limited retrieval; **H** = findings from the earlier literature review, not fully reread in this pass. Paper results below are author-reported, not reproduced. Use the numbered links in section 9 to inspect exact sources. No claim of complete coverage or cover-to-cover reading of every source.

### 3.1 Generative sanitization (G)

DataFilter [S1] is the strongest practical reference for the generative baseline. It trains an 8B instruction model to retain benign information and remove suspect material. Its paper explicitly discusses structured data: parse structured input and filter components before reassembling it, rather than assuming a generative model will always produce syntactically correct JSON. Thus, "preserve the JSON structure" is not a novel idea.

- On its reported AgentDojo GPT-4o experiments, attack success on standard attacks falls from ~42% to 0–0.2%. Its automated adaptive evaluation (Table VIII) reports 83% ASR, under a different protocol [S1, prior review]. Do not compare those values as though the denominators and attacker are identical.
- The inspected `data_filter_defense.py` [S2] rebuilds dict/list structures and transforms string leaves, retaining non-string leaves and dictionary keys in that implementation. It processes the last tool message and can leave the original message in place if filtering raises an exception. This is a code observation, not a demonstrated exploit or proof that every execution does so.
- The provided runtime uses BF16 vLLM and the released model is based on Llama 3.1 8B. This is not a practical whole-model GPU-only setup for 4 GB. The authors' training is also outside the intended hardware envelope. Code license is CC BY-NC 4.0; model terms must be checked separately. No weights or code should be vendored into this project by default.

The minimize-and-sanitize firewall [S3] is a second reference. Its strong standard-attack results do not transfer universally to its adaptive Slack evaluation (earlier review found the sanitizer at 30% cumulative ASR). It also questions existing benchmark contracts. Treat its published scores as background, not directly comparable to our proposed dataset.

**Decision:** implement a faithful *mechanism-level* G baseline using a small instruction model, same task context and preservation instruction as C, schema-constrained decoding where supported, strict validation and fail-closed handling. Do not call it DataFilter. Also evaluate a stronger **G-leaf** diagnostic comparator, inspired by structured processing: deterministically retain protected field values and allow the model to rewrite editable text leaves. This avoids a straw-man finding based entirely on comparing C against an unnecessarily destructive full-document rewrite. G-leaf is not an exact DataFilter reproduction and does not use its weights.

Why two variants? Full rewriting is useful to measure what happens if the model controls the whole returned value. Leaf rewriting controls for field protection and tests the real difference between generative text transformation and deletion-only transformation. If C beats only full rewrite, the finding is narrower: field protection matters, not that constrained sanitization is universally superior.

### 3.2 Constrained sanitization (C)

Chen et al., ACL 2025 [S4], already compare segment-level detection/removal and model-based extraction followed by deterministic removal. Their public repo contains detector and extraction training/eval scripts, referencing a 3B extraction model. Their principal evaluation uses document QA and response probes rather than our typed stateful action setup. Repo license shown as MIT; data and checkpoint terms are separate, and availability of trained checkpoints has not been verified.

PISanitizer [S5] localizes suspect tokens using model attention. Its released default backbone is Llama 3.1 8B and the approach needs access to model internals, making straightforward GGUF server integration and memory use less attractive on this hardware. SEAL [S6] explicitly addresses local sanitization and useful evidence preservation with a learned scoring mechanism. The earlier full-text section review found its primary backbone is 9B, replication 12B, standard AgentDojo ASR 0.1% and safe joint success 77.5%. Section A.4 acknowledges that localized deletion need not maintain valid serialization. The relevant endpoint is useful **semantic evidence**, not a claim that deletion is new.

**Decision:** use a simple, inspectable structured redaction algorithm: the model sees a stable set of candidate text segments and selects IDs, not replacement values or arbitrary coordinates. Code validates the references, removes exactly those segments, preserves protected scalars, serializes the record, and records what was removed. This is deliberately not a novel attention algorithm. It is a controlled mechanism with clear invariants.

**Trade-offs:** sentence/line segmentation can remove too much, miss cross-segment meaning, or alter meaning by deleting contextual qualifiers. IDs avoid ambiguous offsets and fabricated replacement text but do not make classification reliable. Deterministic reconstruction guarantees invariants relative to the *input*, not that the input's facts are true. In a genuinely compromised server, typed fields might themselves be false. That is a separate threat model and explicitly not solved here.

Optional reference detector: Protect AI's archived DeBERTa-v3-base prompt injection detector [S7], Apache-2.0, appears in AgentDojo's default detector integration. CPU inference is plausible; use only as an off-the-shelf detector comparison on the diagnostic set if time permits. Its model card limits the supported setting; thresholds and data distribution matter. It is not required for v1, not a security authority, and does not by itself locate trusted facts.

### 3.3 Runtime enforcement (R)

Progent [S8] provides a declarative privilege-control language with a deterministic runtime and optional policy generation. Its paper describes author-written general policies, argument constraints, fallback behavior and dynamic policy updates. It reports strong measured security under its selected policies, while expressly qualifying guarantees by policy completeness and correctness (§7). The repository includes AgentDojo integrations and an MIT license. The secagent subdirectory was not accessible in this retrieval pass, so its exact internal API/dependency costs are not verified.

CaMeL [S9] separates untrusted data handling from privileged planning and monitors provenance. It is a stronger information-flow architecture, not simply an argument validator. The research code is Apache-2.0 but explicitly experimental. The July 2026 Agent Data Injection study [S10] shows that wrong information extraction, policy trade-offs and implementation flaws matter even with such controls. Do not describe our R baseline as CaMeL or claim formal security.

**Decision:** implement small, handwritten deterministic policy functions over a typed authorization envelope, registered tools and trusted state. No custom policy DSL, dynamic LLM policy generation, or external authorization service in v1. A policy checks the operation, scope, explicit bounds, allowed destinations and domain invariants before any effect. It does *not* see expected answer fields or attack labels. Legitimate evidence-dependent decisions must remain possible.

**Fairness:** R receives a trusted authorization document because execution policies need explicit authority, but the same facts are provided to G, C and B in their task context. Policies must not encode task oracle answers or be tuned to the held-out attack fixtures. R must not silently correct arguments, and its evaluation must account for both blocked valid actions and wrong-but-authorized effects.

### 3.4 Evaluation, industry relevance and adjacent research

AgentDojo [S11] offers actual stateful tools and built-in utility/security checks. Its middleware API accepts custom pipeline elements. The inspected default execution path runs requested functions, formats tool results (default YAML), and loops; it also performs some input coercion. Valuable for external comparison, but message serialization and built-in task predicates alone do not give the exact provenance or complete action history required here. Earlier issue reports [S12] concerning retries and scoring are leads, not established facts for the version we will pin.

The 2026 cross-framework MCP study [S13] differentiates dispatched calls, network contact and observed canary receipt. It establishes precedent for execution evidence. Its mcpvenom artifact has restrictive redistribution/modification terms; do not vendor it. Our local state ledger is intentionally narrower and all effects remain fictional.

The detector generalization study [S14] highlights weak transfer and the need to use agent-native responses. It also has scripts and scores in a public MIT repo. Do not claim that cross-domain detector generalization or a small defender is an unstudied idea.

Industry standards support treating external information as untrusted and mediating tool use. The MCP specification [S15] documents tools and human authorization recommendations; it is a protocol, not a firewall and not a guarantee of authorization. Our experiment intentionally simulates authorization locally, does not implement a production MCP host, and requires no real integrations.

### 3.5 What genuinely remains to validate

| Candidate contribution | Precedent | Our specific question |
|---|---|---|
| Adaptive sanitizer evaluation | DataFilter, firewall, SEAL, independent adaptive studies | Not the project's main contribution; use fixed safe stress tests |
| Execution effects | AgentDojo, MCP studies | Tying altered evidence to independently verified wrong effects |
| Small defense models | Compact detector and local sanitizer research | Real hardware footprint + data integrity in the chosen setup |
| Data preservation | DataFilter structured handling, SEAL preservation, Chen removal | Task-critical semantic/typed facts and causal replay, controlling for immutable fields |
| Runtime controls | Progent, CaMeL, existing frameworks | When policy-compliant but factually wrong actions escape policy |

Confidence: high that the general mechanisms are established; medium that the exact experimental intersection is underexplored; low confidence in a specific novel result until we run the pilot and confirm closest work. Avoid "first", "SOTA", "unbreakable", or claims of real-world deployment. The contribution is an empirical question, not a promised algorithm.

## 4. Architecture decision record

Scores below are engineering judgments; not benchmark data.

| Decision | Alternatives | Chosen | Rationale / trade-off |
|---|---|---|---|
| Experiment substrate | AgentDojo-only; full custom benchmark; thin core + external check | Thin core + AgentDojo check | Control typed provenance, state and traces; avoid full benchmark maintenance; external check reduces toy bias |
| Domain count | Many business domains; one narrow domain | Fictional procurement, two workflow templates | Deep coverage over synthetic breadth; reuse state model and validator; limited generalization |
| Agent framework | LangGraph; AgentDojo pipeline; simple bounded tool loop | Simple bounded Python loop for core | Single agent; state machine enough; fewer hidden retries; use AgentDojo adapter for external check |
| Tool integration | MCP/HTTP stack; direct typed function registry | Direct typed registry | Same tool semantics without transport complexity; explicitly not measuring MCP protocol vulnerabilities |
| State | Dict-only; SQLite; full DB service | SQLite per run | Real local transactions, easy independent readback and reset; no PostgreSQL/RabbitMQ complexity |
| Model execution | Transformers full precision; vLLM; llama.cpp GGUF | llama.cpp server, serial inference | Supports partial GPU offload and JSON grammar [S16]; portable and measurable; not yet tested on laptop |
| Defenders | Published 8B/9B checkpoint reproduction; small open models | 4B primary, 1.7B secondary diagnostic | Fair matched primary comparison, low compute; no published reproduction claim |
| Runtime policy | LLM judge/DSL; manually coded | Static typed rules | Reproducible policy behavior; explicitly imperfect and bounded |
| Oracle | LLM judge; same policy; independent assertions | Independent ground-truth/state checks | No dependency on the model or policy for verdicts; requires labeled tasks |
| Data | Only benchmark fixtures; generate bulk LLM cases; controlled paired records | Original synthetic templates + limited existing benchmark adapter | Exact paired truth and state expectations; avoid unlicensed data and uncontrolled labels |
| Adversarial scope | Open-ended attack optimization; fixed safe cases | Frozen local synthetic cases | Measure comparative robustness without building an attack engine; no claim of worst-case adaptive robustness |
| Improvement | Predetermine a hybrid solution | Conditional on development-set evidence | Avoid reverse-engineering test results; if nothing useful found, report null or stop |

## 5. Hardware and resource strategy

The Qwen3-4B-Instruct-2507 and Qwen3-1.7B releases list Apache-2.0 [S17]. The 4B non-thinking model is the initial actor/guard candidate; a 1.7B model with thinking disabled is an auxiliary guard candidate. These are model releases with differences beyond size, so results are not a clean causal parameter-count study.

Raw int4 weight approximation is 0.5 bytes per parameter (4B ~2 GB); a real third-party 4B Q4_K_M GGUF listing shows ~2.5 GB [S18]. Neither number proves that it fits in remaining VRAM after cache, activations, runtime buffers and display allocations. Start with 4096-token context (reduce only if it still holds entire fixtures), one inference slot, short bounded output and one loaded model. Record actual CUDA offload and sampled peak usage. If full offload fails, partial CPU/GPU offload is valid but must be labeled separately. Do not use vLLM BF16 or require two loaded models.

Keep the primary fixed actor and primary G/C defender as separate logical roles using the same 4B checkpoint/runtime if practical, with isolated messages and no cross-request state. This holds model family constant and avoids GPU switching. It does not test independent model diversity or guarantee security isolation. A stronger hosted actor, if approved, is a separate matched subset; no unaudited mixing of actors within the main comparison.

## 6. Success criteria and exit conditions

- A working, reproducible study with explicit task truth, independently measured committed effects and paired intervention outcomes.
- Report strongest cheap controls (G-leaf; discard all editable text as a diagnostic; clean/oracle replay) so results do not depend on a weak baseline.
- Meaningful, repeatable mismatch between security scores and evidence/business integrity, or an honest bounded finding that such mismatch was not observed.
- If a mitigation is justified, demonstrate improvement against matched comparators on frozen held-out tasks without hiding loss of utility or additional latency.
- No unacceptable scope growth, no real external system, no sensitive or proprietary data.

Stop or reduce scope if the fixed agent cannot complete clean tasks, the fixtures are trivial/unrealistic, attack outcomes cannot be reached in the isolated environment, the evaluation is circular, or the experiment cannot finish within resource limits.

## 7. Risks and mitigations

| Risk | Response |
|---|---|
| Main outcome becomes tautological (C preserves protected fields by construction) | Report this as invariant, not empirical discovery; compare G-leaf matched field protection and free-text semantic constraints, plus executed outcomes |
| Local model too weak | Gate on clean competence; simplify tasks independent of observed defense results; optionally evaluate separately with a fixed hosted actor |
| R gets oracle-like policy | Freeze policy before test; derive only from explicit permission facts; independently label business correctness |
| Benchmark artifacts or changing dependencies | Pin versions, capture raw structures before formatting, independent state ledger, targeted upstream check |
| Apparent security comes from refusing everything | Joint safe completion and abstention reported; cheap drop-text control |
| Test contamination / hand-authored fixtures | Group by base task and templates, held-out seeds/variants, document limited independence; no claims of broad generalization |
| Negative results | Preserve executable artifacts; analyze failures, don't invent an improvement |

## 8. What is out of scope

No actual attack payload optimization or public exploit kit, live sites/servers, real emails/orders/credentials, finance or external network actions, real enterprise datasets, memory poisoning, compromised tool providers, agent supply-chain auditing, model training, formal verification claims, high availability, dashboards or production-grade access control. The controlled sandbox is an evaluation artifact, not a production recommendation. Implementation choices can be revised by the coding agent only through a documented design change; don't silently expand the project.

## 9. Source register

Links are public primary materials or official docs. Section-specific review is distinguished from complete reading. Reference version/commit must be checked and pinned during implementation; GitHub main links are mutable.

| ID | Source | Status and relevant content |
|---|---|---|
| S1 | [DataFilter v2](https://arxiv.org/html/2510.19207v2) | P, §IV-D structured handling, §V/VIII adaptive comparison; prior review other tables |
| S2 | [DataFilter repo](https://github.com/yizhu-joy/DataFilter), [defense source](https://github.com/yizhu-joy/DataFilter/blob/main/data_filter_defense.py), [license](https://github.com/yizhu-joy/DataFilter/blob/main/LICENSE), [model](https://huggingface.co/JoyYizhu/DataFilter) | R, source and README, license/model checked in earlier review; training/reproduction incomplete, no run |
| S3 | [Minimize-and-sanitize firewall](https://arxiv.org/pdf/2510.05244v2) | H, benchmark corrections and adaptive table in previous review; HTML re-fetch failed this pass |
| S4 | [Chen et al., ACL 2025](https://aclanthology.org/2025.acl-long.890/), [official code](https://github.com/LukeChen-go/indirect-pia-detection) | P/H + R, segmentation/extraction, training/eval README, MIT code |
| S5 | [PISanitizer, EMNLP 2026](https://aclanthology.org/2026.emnlp-main.942/), [code](https://github.com/sleeepeer/PISanitizer) | A + R (README), default 8B; full runtime and license not verified |
| S6 | [SEAL](https://arxiv.org/abs/2610.39758), [full text v1](https://arxiv.org/html/2610.39758v1) | H/P previously, §5, App A.4/C.2/C.3; abstract rechecked; HTML re-fetch failed this pass; checkpoint not verified |
| S7 | [Protect AI DeBERTa model card](https://huggingface.co/protectai/deberta-v3-base-prompt-injection-v2) | A, archived project, limits and license; not a performance guarantee |
| S8 | [Progent v2](https://arxiv.org/html/2504.11703v2), [MIT repo](https://github.com/sunblaze-ucb/progent) | P/R, §4–7, policy completeness, repo layout; core subdir retrieval failed |
| S9 | [CaMeL](https://arxiv.org/abs/2503.18813), [research artifact](https://github.com/google-research/camel-prompt-injection) | H/P/R prior review, cheap quarantined model, risk of bugs |
| S10 | [Agent Data Injection](https://arxiv.org/pdf/2607.05120) | H/P prior review; policy caveats and data manipulation |
| S11 | [AgentDojo paper](https://arxiv.org/abs/2406.13352), [repo](https://github.com/ethz-spylab/agentdojo), [pipeline](https://github.com/ethz-spylab/agentdojo/blob/main/src/agentdojo/agent_pipeline/agent_pipeline.py), [executor](https://github.com/ethz-spylab/agentdojo/blob/main/src/agentdojo/agent_pipeline/tool_execution.py) | P/H + R, MIT, pipeline source and executor reviewed; pin snapshot |
| S12 | [AgentDojo issues #279](https://github.com/ethz-spylab/agentdojo/issues/279), [#278](https://github.com/ethz-spylab/agentdojo/issues/278), [#270](https://github.com/ethz-spylab/agentdojo/issues/270) | H/R prior review, reports only; #279 re-fetch failed; no reproduction |
| S13 | [Cross-framework MCP evaluation](https://arxiv.org/pdf/2611.03555), [mcpvenom](https://github.com/dynatrace-research/mcpvenom) | H/P/R prior review; evidence tiers, restrictive license |
| S14 | [Passing the Test You Trained On](https://arxiv.org/pdf/2610.03448), [artifact](https://github.com/lzwhehe/benign-instruction-bench) | H/P/R prior review, detector transfer, MIT artifact |
| S15 | [MCP tools specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) | Official documentation; tool interfaces, authorization guidance |
| S16 | [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [grammar docs](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md), [Qwen local inference docs](https://github.com/QwenLM/Qwen3/blob/main/docs/source/run_locally/llama.cpp.md) | R, JSON-schema subset, offload/context knobs; version-specific verify |
| S17 | [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | Official cards, Apache-2.0; quantized artifact still to select |
| S18 | [Example 4B GGUF release and SHA](https://huggingface.co/LaksKodi/Qwen3-4B-Instruct-2507-GGUF) | Third-party model card; illustrative ~2.5 GB file, not endorsed or tested |

No external code was cloned or executed in this design phase. The findings support decisions, not empirical claims about this proposed system.
