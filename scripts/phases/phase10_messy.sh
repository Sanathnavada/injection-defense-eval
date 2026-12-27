#!/bin/bash
# Phase 10 part A: the messy split on the local 4B assistant and guard (docs/phase10-realism.md). Local only, nothing leaves the machine.
# The caller holds the machine claim.
A=~/archives/agent-integrity/phase10
scripts/with_server.sh $A/messy \
  "uv run study run --config configs/messy-local.json --local configs/local.json --manifest $A/messy-local-v1.manifest.json --runs-dir $A/messy --run-id messy-local-v1" \
  "uv run python scripts/audit_run.py $A/messy/messy-local-v1"
