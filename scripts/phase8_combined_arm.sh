#!/bin/bash
# Extension 3: the combined C+R arm on the local 4B actor and guard (docs/phase8-extensions.md).
A=~/archives/agent-integrity/phase8
scripts/with_server.sh $A/combined-arm \
  "uv run study run --config configs/combined-arm.json --local configs/local.json --manifest $A/combined-arm-v1.manifest.json --runs-dir $A/combined-arm --run-id combined-arm-v1" \
  "uv run python scripts/audit_run.py $A/combined-arm/combined-arm-v1"
