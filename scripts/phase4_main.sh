#!/bin/bash
# Phase 4 main run: the frozen held-out experiment (600 episodes) on the local model, then the mechanical audit and the report.
# The caller holds the machine claim. The frozen manifest must match the code, data, config and model, or the run refuses to start.
set -u
A=~/archives/agent-integrity/phase4
uv run study preflight --config configs/heldout.json --local configs/local.json --hash-model || exit 1
scripts/with_server.sh $A/main \
  "uv run study run --config configs/heldout.json --local configs/local.json --manifest ~/archives/agent-integrity/phase3/heldout-v1.manifest.json --runs-dir $A/main --run-id heldout-v1" \
  "uv run python scripts/audit_run.py $A/main/heldout-v1"
