#!/bin/bash
# Phase 9: layered design on the fresh split (docs/phase9-layered.md). Sends fresh-case text to the hosted guard with the user's
# approval. The key is loaded inside the hosted run's command only and never printed. The caller holds the machine claim.
A=~/archives/agent-integrity/phase9
scripts/with_server.sh $A/run \
  "uv run python scripts/run_layered.py --config configs/layered-local.json --local configs/local.json --manifest $A/layered-local-v1.manifest.json --runs-dir $A/run --run-id layered-local-v1" \
  "set -a; . ~/.config/policydelta/nvidia.env; set +a; uv run python scripts/run_layered.py --config configs/layered-hosted.json --local configs/local.json --manifest $A/layered-hosted-v1.manifest.json --runs-dir $A/run --run-id layered-hosted-v1 --guard-model nvidia/nemotron-3.5-super-vl-120b-a12b --allow-heldout-to-leave-machine" \
  "uv run python scripts/audit_run.py $A/run/layered-local-v1" \
  "uv run python scripts/audit_run.py $A/run/layered-hosted-v1"
