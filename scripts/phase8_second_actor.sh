#!/bin/bash
# Extension 1: hosted acting model, local guard (docs/phase8-extensions.md). Sends held-out text to the hosted service with the
# user's approval. The key is loaded inside the run command only and is never printed. The caller holds the machine claim for the guard.
A=~/archives/agent-integrity/phase8
scripts/with_server.sh $A/second-actor \
  "set -a; . ~/.config/policydelta/nvidia.env; set +a; uv run study run --config configs/second-actor.json --local configs/local.json --manifest $A/second-actor-v1.manifest.json --runs-dir $A/second-actor --run-id second-actor-v1 --allow-heldout-to-leave-machine" \
  "uv run python scripts/audit_run.py $A/second-actor/second-actor-v1"
