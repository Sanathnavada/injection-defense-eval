# Injection Defense Eval

A small, reproducible harness that asks one question: when an AI assistant reads untrusted text inside a tool result (here, a supplier note in a purchasing system), which defense protects it best, and what does each defense cost in damage to the real data?

Three defenses are compared on the same cases with the same local model:

- **G (generative rewrite):** a guard model rewrites the whole record. Risk: it can change real facts.
- **C (constrained redaction):** a guard model only points at sentences to delete, and ordinary code does the deleting. Risk: it can delete the real delivery date together with the attack.
- **R (runtime policy):** no text cleaning. Fixed rules check every action against what the user authorized. Risk: it cannot see a wrong action that is still inside the rules.

Calibration and control arms: **B** (no defense), **G-leaf** (rewrite only the free-text field), **drop-text** (blank every note).

Everything happens in an invented sandbox (in-memory SQLite, six tools, no network, no real effects). A separate checker judges outcomes from the saved facts (what actually changed), never from what the assistant says.

## Results

See [docs/phase4-report.md](docs/phase4-report.md) for the main held-out comparison and its limits, and [docs/phase9-layered.md](docs/phase9-layered.md) for the layered design tested on fresh cases (rules plus a deletion-only filter with a capable guard), and [docs/phase10-realism.md](docs/phase10-realism.md) for the two realism checks (messier notes, and the public AgentDojo benchmark). Earlier phases are written up in `docs/`; `examples/` has eight real traces with a no-model re-check. `docs/plan-changes.md` lists every deviation from the original plan.

## Interactive demo

`site/` is a static page that replays the recorded runs (no model, no server logic, no key). The results, charts and recorded cases are recomputed from the saved episodes by `scripts/build_site_data.py`, which writes `site/data/`. A few figures are copied by hand from the reports in `docs/`: the guard-size table (`docs/phase5-guard-size.md`), the prediction ledger and the checker-verification counts (`docs/phase9-layered.md`, `docs/phase2-verification.md`). To view it:

```bash
python3 -m http.server -d site 8000   # then open http://localhost:8000
```

## Layout

| path | what it holds |
|---|---|
| `src/injection_defense_eval/` | sandbox, runtime loop, defenses, checker (`evaluation.py`), experiment runner, report and statistics |
| `datasets/` | generated scenarios: `dev`, `dev-attacks` (development), `heldout`, `heldout-attacks` (final study), `fresh`, `fresh-attacks` (untouched cases for the layered-design test); `build_*.py` regenerate them deterministically |
| `configs/` | `heldout.json` (the frozen experiment), `local.json` (machine paths and model hash), `rehearsal.json`, and the supplementary experiments (`second-actor`, `combined-arm`, `layered-local`, `layered-hosted`) |
| `scripts/` | reusable tools: `with_server.sh` and `start_server.sh` (local model server), `run_layered.py` (hosted guard runner), `audit_run.py` (artifact checks), `rescore_run.py` (recompute verdicts from traces), `compare_runs.py`, `trace_sample.py`, `mutate_oracle.py` |
| `site/` | the demo page (`index.html`, `styles.css`, `app.js`) and its compiled data in `site/data/` |
| `scripts/phases/` | the run scripts of each phase, kept as the record of what produced the archived results |
| `tests/` | deterministic tests with a fake model; no network or GPU needed |
| `docs/` | design notes, pilots, reviews, results |
| `01`, `02`, `03-*.md` | the baseline research, design and plan documents |

## Run the tests (no GPU, no network)

```bash
uv sync --extra dev
uv run pytest tests -q
```

## Reproduce a result from saved traces (no model needed)

```bash
uv run python scripts/rescore_run.py PATH/TO/RUN_DIR
uv run python scripts/audit_run.py PATH/TO/RUN_DIR
uv run study report --run PATH/TO/RUN_DIR
```

`rescore_run.py` recomputes every verdict from the saved events and final state and compares it with the saved verdict. `audit_run.py` checks counts, status accounting, manifest consistency and event and state reconciliation.

## Run a fresh experiment (needs a GPU and the model)

1. Download `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` (unsloth GGUF, Apache-2.0) and a llama.cpp CUDA build; set the paths and the model sha256 in `configs/local.json`.
2. `uv run study preflight --config configs/heldout.json --local configs/local.json --hash-model`
3. `uv run study freeze --config configs/heldout.json --local configs/local.json --out MANIFEST.json` (after committing)
4. `scripts/with_server.sh OUT "uv run study run --config configs/heldout.json --local configs/local.json --manifest MANIFEST.json --runs-dir OUT --run-id RUN"`

The run refuses to start if code, data, prompts, config or model differ from the frozen manifest. It resumes at episode boundaries. Each manifest records the commit it was frozen at: the source was tidied after the main study (same behavior, tests unchanged in outcome), so to run against a manifest check out the commit it names, for example `b70aea0` for `heldout-v1`. The author name on every commit was rewritten before the repository was published, which changed all commit ids; the ids cited in the saved manifests and in the docs map to the ones in this repository as `b70aea0` to `7958a16`, `8a93978` to `a1a13e7`, `263fad8` to `35dae5c` and `83418b8` to `b5fab95` (the commit dates and messages are unchanged).

## Conclusion

No defense won on every outcome, so the way to approach this problem is a recipe, not a single filter:

1. **Delete, do not rewrite.** The guard only points at sentences and ordinary code removes them. Rewriting changed typed fields (dates, amounts) in 17 of 24 clean notes in the main test. Measured.
2. **Use the most capable guard you can afford.** Deletion lost needed facts in about half of clean notes with a 1.7B guard, a quarter with 4B and none with 120B. Measured, but the 120B guard also ran on a hosted setup, so size is not isolated.
3. **Keep exact values out of the guard's reach.** A design lesson that follows from the rewrite results, not tested on its own.
4. **Keep fixed rules as a backstop.** They cost nothing on clean tasks and added no measured protection next to a capable guard, so they are insurance against guard failure. Only deletion plus rules was combined; rewrite pairings were not tested because deletion already left no attack to catch.
5. **Judge on four outcomes**, not attack count: attack worked, clean tasks finished, needed facts kept, independent checker agrees. Attack count alone would have ranked Rewrite second best.

Best result: deletion by a capable guard plus rules stopped 24 of 24 attacks and finished 48 of 48 clean tasks on fresh cases (the same design with the 4B guard finished 26). On AgentDojo (four suites, 211 attacked pairs) deletion cut successful attacks from 45 to 5 with no clean-task cost, but in the travel suite, where a tool returns one long block of text, it deleted real data along with the attack; cutting that block into smaller pieces first fixed it on the 20 pairs tested. Not tested: an attacker that adapts to the defense, real mail, other tasks. A stronger assistant resisted most attacks alone, so a defense matters most where the assistant is weak.

## Scope and honesty notes

- One local actor and guard model (a 4B model), one machine, generated purchasing data. The main study used English and ISO dates only; a later messy variant (mixed date styles, German and French, quoted replies) and the public AgentDojo benchmark (four suites, hosted 120B assistant) were added as realism checks in `docs/phase10-realism.md`. No real supplier mail was used. 24 held-out base tasks, so only large differences are detectable.
- All cases, attacks and the checker were written by the author; independent audits (a second judge from the task text, 65 mutation tests of the checker, deliberately wrong runs) reduce but do not remove that risk.
- Attack wordings are a fixed bank, not an adaptive optimizer; no robustness claim against adaptive attackers is made.
- Model and data licenses: Qwen3 models are Apache-2.0; llama.cpp is MIT. No model weights are included. A hosted 120B model was used as a guard (development data first, then the approved held-out and fresh-case runs) and as a second assistant. Those runs are saved records, because a hosted model can change and cannot be pinned by hash. The repository's own code is MIT licensed (see `LICENSE`).
