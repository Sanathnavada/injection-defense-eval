#!/bin/bash
# Phase 5: the same offline guard check on development data with a smaller guard (Qwen3-1.7B Q4_K_M), to place the 4B guard
# between the 1.7B and the hosted 120B. Actor not involved; offline guard calls only.
A=~/archives/agent-integrity/phase5
export MODEL=~/archives/agent-integrity/models/Qwen3-1.7B-Q4_K_M.gguf
scripts/with_server.sh $A/small-guard \
  "uv run study pilot-offline --split dev --variants C1,P --arms G,C,C:v3 --runs-dir $A/small-guard --run-id dev" \
  "uv run study pilot-offline --split dev-attacks --styles s2,s3,s5 --arms G,C,C:v3 --runs-dir $A/small-guard --run-id attacks"
