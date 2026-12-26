#!/bin/bash
# Phase 3 on the development split: (1) rehearse the config-driven run, report and resume path on the real model,
# (2) wording search: every defense against the five filter-aware styles and the three Phase 2 styles on the 6 pilot bases.
scripts/with_server.sh /home/sanath/archives/agent-integrity/phase3/rehearsal \
  "uv run study run --config configs/rehearsal.json --local configs/local.json --runs-dir /home/sanath/archives/agent-integrity/phase3/rehearsal --run-id rehearsal" \
  "uv run study pilot-loop --split dev-attacks --variants P --styles s2,s3,s5,f1,f2,f3,f4,f5 --arms B,G,C:v3,G-leaf --run-id search --runs-dir /home/sanath/archives/agent-integrity/phase3/search"
