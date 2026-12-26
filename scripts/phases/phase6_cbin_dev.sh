#!/bin/bash
# Phase 6 candidate gate on development data: 60 offline guard calls with the local 4B model (docs/phase6-candidate.md).
A=~/archives/agent-integrity/phase6
scripts/with_server.sh $A/cbin-dev "uv run python scripts/phases/cbin_dev.py $A/cbin-dev/out"
