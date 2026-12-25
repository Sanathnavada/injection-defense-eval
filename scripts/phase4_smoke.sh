#!/bin/bash
# Phase 4 smoke: the two longest held-out notes (one per family) through all four arms, to check long-note behavior and
# the real prompt size before the frozen main run. Not part of the study results; the config lives in the archive.
A=~/archives/agent-integrity/phase4
scripts/with_server.sh $A/smoke \
  "uv run study run --config $A/smoke.json --local configs/local.json --runs-dir $A/smoke --run-id smoke"
